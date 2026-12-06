from __future__ import annotations

import re
from pathlib import Path

import pytest

from app import highlight, tables
from app.db.collation import sort_key
from app.db.engine import ResetKind, SQLError, format_value, split_sql
from app.db.sqlite_engine import SQLiteEngine

ROOT = Path(__file__).resolve().parent.parent


def test_data_matches_source_file():
    src = (ROOT / "tests" / "fixtures" / "cinema_sample_db.sql")
    if not src.exists():
        pytest.skip("fixture not available")
    s = src.read_text(encoding="utf-8")
    data = (ROOT / "app" / "db" / "datasets" / "cinema" / "data.sql").read_text(encoding="utf-8")
    assert s[s.index("INSERT INTO"):].strip() == data[data.index("INSERT INTO"):].strip()


def test_hospital_data():
    """Database hospital: the data of the RA study document (9 patients, 6 doctors, 24 visits)."""
    from app.db.engine import data_statements, strip_comments
    stmts = [strip_comments(x).strip() for x in data_statements(["pat", "doc", "vis"])]
    assert [s.split()[2] for s in stmts] == ["pat", "doc", "vis"]
    assert [s.count("(") for s in stmts] == [9, 6, 24]


def test_tables_and_counts(engine, sandbox):
    info = {t.name: t for t in engine.tables(sandbox)}
    assert set(info) == {"cinema", "movie", "customer", "employee", "actor", "copy", "rental",
                         "reservation", "performance", "movie_cast", "pat", "doc", "vis",
                         "nf_program", "nf_timetable", "nf_movie", "nf_enrollment", "nf_person_raw",
                         "nf_orders_raw", "nf_orders_flat", "nf_customer", "nf_order", "nf_category",
                         "nf_product", "nf_order_item", "tx_account", "tx_flight", "tx_booking",
                         "ph_title", "ph_copy"}
    assert (info["pat"].row_count, info["doc"].row_count, info["vis"].row_count) == (9, 6, 24)
    assert (info["nf_orders_flat"].row_count, info["nf_order_item"].row_count) == (9, 9)
    assert (info["tx_account"].row_count, info["ph_title"].row_count, info["ph_copy"].row_count) == (3, 5000, 10001)
    assert info["movie"].row_count == 10 and info["performance"].row_count == 11
    rental = info["rental"]
    assert [c.name for c in rental.columns if c.pk] == ["copy_n", "personal_n", "customer_n"]
    assert {fk.ref_table for fk in rental.foreign_keys} == {"copy", "employee", "customer"}
    assert next(c for c in info["copy"].columns if c.name == "name_m").fk == ("movie", "name_m")


def test_czech_collation():
    words = ["Čáp", "Cesta", "Chrudim", "Hrad", "Zebra", "Žába", "Řeka", "Rak", "Iva", "ahoj"]
    assert sorted(words, key=sort_key) == ["ahoj", "Cesta", "Čáp", "Hrad", "Chrudim", "Iva", "Rak", "Řeka",
                                           "Zebra", "Žába"]


def test_order_by_uses_collation(engine):
    res = engine.run("SELECT director FROM movie GROUP BY director ORDER BY director", engine.pristine())
    assert [r[0] for r in res[0].rows] == ["Bínovec V.", "Čáp F.", "Frič M.", "Vávra O."]


def test_foreign_keys_enforced(engine, sandbox):
    with pytest.raises(SQLError, match="FOREIGN KEY"):
        engine.run("INSERT INTO copy VALUES (99, 'No such movie')", sandbox)


def test_like_is_case_sensitive(engine, sandbox):
    assert engine.run("SELECT name FROM customer WHERE name LIKE 'n%'", sandbox)[0].rows == []
    assert len(engine.run("SELECT name FROM customer WHERE name LIKE 'N%'", sandbox)[0].rows) == 1


def test_multiple_statements_and_messages(engine, sandbox):
    res = engine.run("CREATE TABLE t1 (a INT); INSERT INTO t1 VALUES (1),(2),(3); SELECT * FROM t1;", sandbox)
    assert [r.returns_rows for r in res] == [False, False, True]
    assert res[1].rowcount == 3 and len(res[2].rows) == 3


def test_error_keeps_partial_results(engine, sandbox):
    with pytest.raises(SQLError) as e:
        engine.run("SELECT 1; SELECT * FROM nonexistent; SELECT 2", sandbox)
    assert e.value.index == 1 and len(e.value.results) == 1 and "no such table" in e.value.message


def test_pristine_is_never_changed(engine):
    engine.run("DELETE FROM movie_cast", engine.pristine())
    assert engine.run("SELECT COUNT(*) FROM movie_cast", engine.pristine())[0].rows[0][0] == 9


def test_rollback_mode(engine, sandbox):
    engine.run("DELETE FROM movie_cast; COMMIT;", sandbox, rollback=True)
    assert engine.run("SELECT COUNT(*) FROM movie_cast", sandbox)[0].rows[0][0] == 9


def test_attach_and_load_extension_denied(engine, sandbox):
    with pytest.raises(SQLError):
        engine.run("ATTACH DATABASE 'x.db' AS x", sandbox)
    with pytest.raises(SQLError):
        engine.run("SELECT load_extension('x')", sandbox)


def test_restricted_pragmas(tmp_path):
    eng = SQLiteEngine(tmp_path / "c.db", tmp_path / "sb", restricted=True)
    sb = eng.create_sandbox("w")
    with pytest.raises(SQLError):
        eng.run("PRAGMA foreign_keys = OFF", sb)
    eng.run("PRAGMA table_info(movie)", sb)


def test_timeout(tmp_path):
    eng = SQLiteEngine(tmp_path / "c.db", tmp_path / "sb", timeout_s=0.3)
    sb = eng.create_sandbox("slow")
    with pytest.raises(SQLError) as e:
        eng.run("WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) SELECT COUNT(*) FROM r", sb)
    assert e.value.timeout


def test_max_rows(tmp_path):
    eng = SQLiteEngine(tmp_path / "c.db", tmp_path / "sb", max_rows=3)
    res = eng.run("SELECT * FROM movie", eng.create_sandbox("m"))[0]
    assert len(res.rows) == 3 and res.truncated


def test_reset_kinds(engine, sandbox):
    count = lambda sql: engine.run(sql, sandbox)[0].rows[0][0]
    engine.run("DELETE FROM movie_cast; UPDATE movie SET year = 2000", sandbox)
    engine.reset(sandbox, ResetKind.DATA)
    assert count("SELECT COUNT(*) FROM movie_cast") == 9
    assert count("SELECT COUNT(*) FROM movie WHERE year = 2000") == 0

    engine.run("ALTER TABLE actor ADD COLUMN extra INT; CREATE TABLE mine (a INT); CREATE VIEW v AS SELECT 1 AS a",
               sandbox)
    engine.reset(sandbox, ResetKind.STRUCTURE)
    assert "extra" not in [c.name for t in engine.tables(sandbox) if t.name == "actor" for c in t.columns]
    assert "mine" in [t.name for t in engine.tables(sandbox)]          # own objects stay

    engine.reset(sandbox, ResetKind.OWN_OBJECTS)
    names = {t.name for t in engine.tables(sandbox)}
    assert "mine" not in names and "v" not in names and "movie" in names

    engine.run("DROP TABLE movie_cast; CREATE TABLE z (a INT)", sandbox)
    engine.reset(sandbox, ResetKind.ALL)
    names = {t.name for t in engine.tables(sandbox)}
    assert "movie_cast" in names and "z" not in names


def test_reset_data_recreates_dropped_table(engine, sandbox):
    engine.run("DROP TABLE movie_cast", sandbox)
    engine.reset(sandbox, ResetKind.DATA)
    assert engine.run("SELECT COUNT(*) FROM movie_cast", sandbox)[0].rows[0][0] == 9


def test_split_sql():
    assert split_sql("SELECT ';' AS a; -- c;\nSELECT 2;") == ["SELECT ';' AS a", "-- c;\nSELECT 2"]
    assert split_sql("-- only comment") == []
    assert len(split_sql("SELECT 'it''s'; SELECT \"a;b\" FROM t")) == 2


def test_format_value():
    assert format_value(None) is None
    assert format_value(1280.0) == "1280"
    assert format_value(3.5) == "3.5"
    assert format_value(True) == "TRUE"


def test_highlight_rows_and_groups(engine):
    pristine = engine.pristine()
    cols, rows, flags = tables.fetch(engine, pristine, "SELECT name_m, year FROM movie ORDER BY year, name_m",
                                     ["year < 1940"])
    gc = highlight.GroupColors()
    rules = [{"rows": "year < 1940", "color": "green", "else": "removed"}]
    st = highlight.apply_rules(rules, highlight.TableContext(cols, rows, flags, gc))
    assert st.row_colors[:5] == ["g"] * 5 and st.row_colors[5] == "r" and 5 in st.strike
    rules = [{"groups": ["year"]}]
    highlight.collect_groups(rules, cols, rows, gc)
    st = highlight.apply_rules(rules, highlight.TableContext(cols, rows, {}, gc))
    assert st.row_colors[0] == "b" and st.row_colors[5] == "o"


def test_erd_model(engine, sandbox):
    """The data model: tables of one dataset + own tables, cardinalities from the constraints, positions."""
    import json
    from app.ui.erd import erd_html, erd_model, only_dataset
    engine.run("CREATE TABLE my_table (id INT PRIMARY KEY, movie TEXT REFERENCES movie)", sandbox)
    tables = only_dataset(engine.tables(sandbox), "cinema")
    assert {t.name for t in tables} == {"actor", "cinema", "copy", "customer", "employee", "movie", "movie_cast",
                                        "performance", "rental", "reservation", "my_table"}
    m = erd_model(tables, {"movie"}, key="cinema", user_pos={"movie": [5, 6], "nothing": [1, 1]})
    fk = {(e["from"], e["col"]): e for e in m["fks"]}
    # copy.name_m is NOT NULL -> exactly one movie; part of the PK -> NOT NULL too; nullable -> 0..1
    assert fk[("copy", "name_m")]["parentMin1"] and not fk[("copy", "name_m")]["childMax1"]
    assert fk[("rental", "copy_n")]["parentMin1"]
    assert not fk[("my_table", "movie")]["parentMin1"]
    assert len(m["fks"]) == 11
    # defaults from erd_layout.yaml, the user's own move wins, unknown tables are ignored
    assert set(m["defaults"]) == {t.name for t in tables} - {"my_table"}
    assert m["pos"]["movie"] == [5, 6] and m["custom"] and "nothing" not in m["pos"]
    assert m["hl"] == ["movie"]
    assert json.loads(__import__("html").unescape(erd_html(m).split('data-model="')[1].split('"></div>')[0])) == m
    # several datasets are stacked below each other
    both = erd_model(engine.tables(engine.pristine()))
    cinema_bottom = max(both["defaults"][t][1] for t in ("movie", "copy", "rental"))
    assert min(both["defaults"][t][1] for t in ("pat", "doc", "vis")) > cinema_bottom


def test_erd_one_to_one(tmp_path):
    from app.db.engine import ColumnInfo, ForeignKey, TableInfo
    from app.ui.erd import relations
    person = TableInfo("person", [ColumnInfo("id", "INT", pk=True)])
    passport = TableInfo("passport", [ColumnInfo("person_id", "INT", pk=True, fk=("person", "id"))],
                         [ForeignKey(["person_id"], "person", ["id"])])
    rel = relations([person, passport])[0]
    assert rel["childMax1"] and rel["parentMin1"]


def test_erd_layout_save(tmp_path, monkeypatch):
    from app.db import datasets
    ds = datasets.load()["hospital"]
    monkeypatch.setattr(datasets, "OVERRIDE_DIR", tmp_path / "over")
    monkeypatch.setattr(ds, "dir", tmp_path / "hospital")
    (tmp_path / "hospital").mkdir()
    path = ds.save_layout({"pat": [100, 50], "VIS": [400, 80], "unknown": [1, 1]})
    assert path == tmp_path / "hospital" / "erd_layout.yaml"
    assert ds.layout() == {"pat": [0, 0], "vis": [300, 30]}
    ds.save_layout({"pat": [7, 7]}, web=True)              # web mode: data/erd_layouts wins
    assert ds.layout() == {"pat": [0, 0]}
    (tmp_path / "over" / "hospital.yaml").write_text("pat: {x: 3, y: 4}\n", encoding="utf-8")   # the old form
    assert ds.layout() == {"pat": [3, 4]}


def test_erd_static_files():
    root = Path(__file__).resolve().parent.parent / "app" / "static"
    js = (root / "erd.js").read_text(encoding="utf-8")
    assert "stErdGetPos" in js and "stErdAuto" in js and "erd_pos" in js
    assert (root / "vendor" / "viz-standalone.js").stat().st_size > 1_000_000


def test_datasets_are_folders():
    from app.db import datasets
    sets = datasets.load()
    assert list(sets)[:2] == ["cinema", "hospital"]
    assert sets["hospital"].tables == ["pat", "doc", "vis"]
    assert sets["cinema"].text("title", "cs") == "Kino"
    for ds in sets.values():                      # every dataset has both engines and data
        assert ds.schema("sqlite") and ds.schema("postgres") and ds.data()


def test_load_datasets(engine):
    sb = engine.create_sandbox("pytest_load")
    engine.load_datasets(sb, ["hospital"], with_data=False)
    names = {t.name: t.row_count for t in engine.tables(sb)}
    assert names == {"pat": 0, "doc": 0, "vis": 0}
    engine.load_datasets(sb, [], with_data=True)
    assert engine.tables(sb) == []
    engine.load_datasets(sb, ["cinema", "hospital"], with_data=True)
    assert len(engine.tables(sb)) == 13
    with pytest.raises(ValueError):
        engine.load_datasets(engine.pristine(), ["cinema"])
    with pytest.raises(ValueError):
        engine.load_datasets(sb, ["nothing"])


def test_teaching_database_is_read_only(engine):
    """Every run on the pristine (teaching) database is rolled back, DDL included."""
    res = engine.run("INSERT INTO pat(pid, pna) VALUES (99, 'X'); SELECT COUNT(*) FROM pat;", engine.pristine())
    assert res[-1].rows[0][0] == 10
    engine.run("CREATE TABLE tmp_x (a INT)", engine.pristine())
    assert engine.run("SELECT COUNT(*) FROM pat", engine.pristine())[0].rows[0][0] == 9
    assert "tmp_x" not in {t.name for t in engine.tables(engine.pristine())}


def test_erd_tables_of_editor(content):
    """Exercise / example cards say which tables their SQL uses (the data model highlights them)."""
    from app.ui.erd import erd_tables_attr, tables_in
    assert tables_in("SELECT m.name_m FROM movie m JOIN copy c ON c.name_m = m.name_m") == ["movie", "copy"]
    assert tables_in("PAT(PNA='JAMES')[PNA,PID] * VIS") == ["pat", "vis"]       # relational algebra, any case
    assert tables_in("SELECT 1") == [] and erd_tables_attr("SELECT * FROM rental") == "rental"
    exercises = [ex for _, ex in content.exercises() if ex.type != "quiz"]       # a quiz has no SQL
    assert sum(1 for ex in exercises if tables_in(ex.solution)) > 0.9 * len(exercises)


def test_scratch_copies_live_in_scratch_dir(tmp_path):
    eng = SQLiteEngine(tmp_path / "c.db", tmp_path / "sb", scratch_dir=tmp_path / "scratch")
    assert eng.sandbox_path("local").parent == tmp_path / "sb"
    assert eng.sandbox_path("local__tx").parent == tmp_path / "scratch"
    from app.db import datasets
    sb = eng.create_sandbox("local__tx")
    eng.load_datasets(sb, datasets.names(), True)            # all datasets: a copy of the template
    assert (tmp_path / "scratch" / "local__tx.db").read_bytes() == (tmp_path / "c.db").read_bytes()
    assert not list((tmp_path / "scratch").glob("*.tmp"))
    eng.drop_sandbox("local")
    assert not (tmp_path / "scratch" / "local__tx.db").exists()


def test_replace_waits_for_a_locked_file(tmp_path, monkeypatch):
    """Windows: OneDrive / an antivirus may hold a fresh file for a moment (WinError 32)."""
    from app.db import sqlite_engine
    real, calls = sqlite_engine.os.replace, []

    def flaky(src, dst):
        calls.append(1)
        if len(calls) < 3:
            raise PermissionError(32, "used by another process")
        real(src, dst)

    monkeypatch.setattr(sqlite_engine.os, "replace", flaky)
    monkeypatch.setattr(sqlite_engine.time, "sleep", lambda s: None)
    src = tmp_path / "a.db"
    src.write_bytes(b"x")
    sqlite_engine.copy_database(src, tmp_path / "b.db")
    assert (tmp_path / "b.db").read_bytes() == b"x" and len(calls) == 3
    assert not list(tmp_path.glob("*.tmp"))
