"""SQL -> relational algebra (app.ra.from_sql): the RA program, translated back to SQL by app.ra, must
return the same rows as the original query (as a set: RA removes duplicates)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from app import ra, tables
from app.db.engine import split_sql, strip_marks
from app.ra.from_sql import SqlToRaError, convert

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def schema(engine):
    return ra.schema(engine, engine.pristine())


def rows_of(engine, sql: str) -> set[tuple]:
    res = tables.last_rows(engine.run(sql, engine.pristine()))
    return {tuple(str(v) for v in r) for r in res.rows}


def same_result(engine, sql: str, ra_src: str) -> bool:
    return rows_of(engine, sql) == rows_of(engine, ra.to_sql(engine, engine.pristine(), ra_src).sql)


CASES = [
    ("SELECT * FROM movie WHERE year < 1940", "movie(year < 1940)"),
    ("SELECT DISTINCT director FROM movie", "movie[director]"),
    ("SELECT name_m, year FROM movie WHERE year BETWEEN 1930 AND 1960 ORDER BY year",
     "movie(year >= 1930 ∧ year <= 1960)[name_m, year]"),
    ("SELECT pna FROM pat WHERE pid IN (SELECT pid FROM vis)", "{pat <pat.pid = vis.pid] vis}[pna]"),
    ("SELECT pna FROM pat p WHERE NOT EXISTS (SELECT 1 FROM vis v WHERE v.pid = p.pid)",
     "{pat !<vis.pid = pat.pid] vis}[pna]"),
    ("SELECT p.pna, d.dna FROM pat p, vis v, doc d WHERE p.pid = v.pid AND v.did = d.did AND d.spe = 'orthoped'",
     "{{pat [pat.pid = vis.pid] vis [vis.did = doc.did] doc}(spe = 'orthoped')}[pna, dna]"),
    ("SELECT * FROM pat NATURAL JOIN vis", "pat * vis"),
    ("SELECT pid FROM pat UNION SELECT pid FROM vis", "pat[pid] ∪ vis[pid]"),
    ("SELECT pid AS x FROM pat EXCEPT SELECT pid FROM vis", "pat[pid->x] \\ vis[pid->x]"),
    ("SELECT a.pna, b.pna AS pna2 FROM pat a, pat b WHERE a.pid < b.pid AND a.pna = b.pna",
     "a := pat\nb := pat\n{a [a.pid < b.pid ∧ a.pna = b.pna] b}[a.pna, b.pna->pna2]"),
    ("WITH o AS (SELECT did FROM doc WHERE spe = 'orthoped') SELECT pid FROM vis WHERE did IN (SELECT did FROM o)",
     "o := doc(spe = 'orthoped')[did]\n{vis <vis.did = o.did] o}[pid]"),
    ("SELECT t.pna FROM (SELECT * FROM pat WHERE pid > 2) t", "t := pat(pid > 2)\nt[pna]"),
    ("SELECT pna FROM pat JOIN vis USING (pid)", "{pat [pat.pid = vis.pid] vis}[pna]"),
    ("SELECT * FROM vis WHERE dvi >= '2012-03-18'", "vis(dvi >= '18.3.2012')"),
    # a derived relation answers to the names of its sources (missing.pid is also pat.pid): the table
    # gets a variable of its own, so that pat2.pid is unambiguous
    ("SELECT DISTINCT pat.* FROM pat JOIN (SELECT pat.pid, vis.did FROM pat CROSS JOIN vis "
     "EXCEPT SELECT pid, did FROM vis) missing ON pat.pid = missing.pid",
     "pat2 := pat\npat3 := pat\nvis2 := vis\nmissing := {pat3 × vis}[pat3.pid, did] \\ vis2[pid, did]\n"
     "{pat2 [pat2.pid = missing.pid] missing}[pat2.pid, pna, pad, pte, pdb]"),
    ("SELECT pna FROM pat WHERE pid IN (SELECT pid FROM pat WHERE pid > 2)",
     "pat2 := pat\npat3 := pat\n{pat2 <pat2.pid = pat3.pid] pat3(pid > 2)}[pna]"),
    ("WITH o AS (SELECT pid FROM vis) SELECT o.pid FROM o, (SELECT pid FROM o) s WHERE o.pid = s.pid",
     "o := vis[pid]\no2 := o\no3 := o\ns := o3[pid]\n{o2 [o2.pid = s.pid] s}[o2.pid]"),
]


@pytest.mark.parametrize("sql,expected", CASES)
def test_conversion(engine, schema, sql, expected):
    conv = convert(sql, schema)
    assert conv.ra == expected
    assert same_result(engine, sql, conv.ra)


def test_notes(schema):
    assert "sql2ra.note.order_by" in convert("SELECT * FROM movie ORDER BY year", schema).notes
    assert "sql2ra.note.set" in convert("SELECT director FROM movie", schema).notes
    assert "sql2ra.note.set" not in convert("SELECT DISTINCT director FROM movie", schema).notes
    assert "sql2ra.note.not_in" in convert("SELECT pna FROM pat WHERE pid NOT IN (SELECT pid FROM vis)", schema).notes


@pytest.mark.parametrize("sql,key", [
    ("SELECT COUNT(*) FROM movie", "sql2ra.err.unsupported"),
    ("SELECT director, year FROM movie GROUP BY director, year", "sql2ra.err.unsupported"),
    ("SELECT * FROM movie m LEFT JOIN movie_cast c ON m.name_m = c.name_m", "sql2ra.err.unsupported"),
    ("SELECT * FROM movie WHERE director IS NULL", "sql2ra.err.unsupported"),
    ("SELECT * FROM movie WHERE name_m LIKE 'A%'", "sql2ra.err.unsupported"),
    ("SELECT year + 1 FROM movie", "sql2ra.err.unsupported"),
    ("SELECT * FROM movie LIMIT 3", "sql2ra.err.unsupported"),
    ("SELECT pid FROM pat UNION ALL SELECT pid FROM vis", "sql2ra.err.unsupported"),
    ("DELETE FROM movie", "sql2ra.err.not_select"),
    ("SELECT * FROM nothing", "sql2ra.err.unknown_table"),
    ("SELECT nothing FROM movie", "sql2ra.err.unknown_column"),
    ("SELECT 1", "sql2ra.err.no_from"),
    ("SELECT * FROM movie; SELECT * FROM pat", "sql2ra.err.one_statement"),
    ("SELECT pna FROM pat WHERE EXISTS (SELECT 1 FROM vis)", "sql2ra.err.uncorrelated"),
    ("SELECT pna FROM pat WHERE pid = 1 OR EXISTS (SELECT 1 FROM vis WHERE vis.pid = pat.pid)",
     "sql2ra.err.subquery_position"),
    ("", "sql2ra.err.empty"),
])
def test_not_convertible(schema, sql, key):
    with pytest.raises(SqlToRaError) as e:
        convert(sql, schema)
    assert e.value.key == key


def test_error_keys_are_translated():
    src = (ROOT / "app" / "ra" / "from_sql.py").read_text(encoding="utf-8")
    keys = set(re.findall(r'"(sql2ra\.(?:err|note)\.\w+)"', src))
    for lang in ("cs", "en"):
        texts = yaml.safe_load((ROOT / "i18n" / f"{lang}.yaml").read_text(encoding="utf-8"))
        assert keys <= set(texts), sorted(keys - set(texts))


def _content_queries(content, language: str):
    for topic in content.topics.values():
        for item in list(topic.examples) + list(topic.exercises):
            if getattr(item, "language", "sql") != language or getattr(item, "steps", None):
                continue
            if item.engines is not None and "sqlite" not in item.engines:
                continue
            text = getattr(item, "sql", None) or getattr(item, "solution", "")
            if text:
                yield topic.id, strip_marks(text)


def test_all_convertible_content_queries_give_the_same_rows(engine, schema, content):
    """Every SELECT of the SQL pages that has an RA counterpart converts to an equivalent RA program."""
    converted = 0
    for topic, sql in _content_queries(content, "sql"):
        stmts = split_sql(sql)
        if len(stmts) != 1 or not re.match(r"\s*(SELECT|WITH|\()", stmts[0], re.I):
            continue
        try:
            conv = convert(stmts[0], schema)
        except SqlToRaError:
            continue
        assert same_result(engine, stmts[0], conv.ra), f"{topic}: {stmts[0]}\n-> {conv.ra}"
        converted += 1
    assert converted >= 80


def test_ra_examples_survive_a_round_trip(engine, schema, content):
    """RA of the RA pages -> SQL (app.ra) -> RA (from_sql) -> the same rows."""
    converted = 0
    for topic, src in _content_queries(content, "ra"):
        sql = ra.to_sql(engine, engine.pristine(), src).sql
        if "CASE WHEN" in sql:                   # ⊆ / ⊂ answer TRUE / FALSE: no relation
            continue
        try:
            conv = convert(sql, schema)
        except SqlToRaError as e:
            assert e.key == "sql2ra.err.too_deep", f"{topic}: {e}"     # division as a double NOT EXISTS
            continue
        assert same_result(engine, sql, conv.ra), f"{topic}: {src}\n-> {conv.ra}"
        converted += 1
    assert converted >= 120
