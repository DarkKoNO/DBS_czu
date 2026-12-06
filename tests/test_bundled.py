"""Bundled PostgreSQL (app/db/bundled.py, docs/DB_PLAN.md phases 2 and 3).

The fast tests need no download. The tests with a real server (download from Maven Central, initdb, start,
moving 18 -> 19) run only with SQLTRAINER_TEST_BUNDLED=1; they use their own runtime folder and a data folder
with diacritics and spaces (like "...\\OneDrive - CZU v Praze\\...\\Databáze_SQL").
"""
from __future__ import annotations

import hashlib
import os
import socket
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.db import bundled
from app.db.bundled import BundledError, BundledServer, default_runtime_dir, platform_id


def server(tmp_path: Path, **kw) -> BundledServer:
    return BundledServer(tmp_path / "runtime", tmp_path / "data" / "postgres", log=lambda line: None, **kw)


def fake_package(tmp_path: Path, monkeypatch, content: bytes, *, pinned: str | None = None,
                 published: str | None = None, version: str = "99.1.0") -> BundledServer:
    """A package served from a local folder (file:// URL) with the given pinned / published SHA-1."""
    repo = tmp_path / "repo"
    repo.mkdir()
    jar = repo / f"pkg-{version}.jar"
    jar.write_bytes(content)
    sha = hashlib.sha1(content).hexdigest()
    (repo / f"pkg-{version}.jar.sha1").write_text(published or sha, encoding="ascii")
    monkeypatch.setitem(bundled.PACKAGES, (version, platform_id()), pinned or sha)
    return server(tmp_path, version=version, base_url=repo.as_uri() + "/pkg-{ver}.jar")


def jar_bytes(tmp_path: Path, files: dict[str, bytes]) -> bytes:
    path = tmp_path / "build.jar"
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return path.read_bytes()


# ------------------------------------------------------------------ fast: failures and their codes
def test_download_failure(tmp_path):
    s = server(tmp_path, base_url=(tmp_path / "missing").as_uri() + "/pkg-{ver}.jar")
    with pytest.raises(BundledError) as e:
        s.ensure_runtime()
    assert e.value.code == "E7001"


def test_checksum_mismatch_deletes_file(tmp_path, monkeypatch):
    s = fake_package(tmp_path, monkeypatch, b"not the expected file", pinned="0" * 40)
    with pytest.raises(BundledError) as e:
        s.ensure_runtime()
    assert e.value.code == "E7002"
    assert not list((tmp_path / "runtime").rglob("*.jar"))


def test_published_checksum_must_agree(tmp_path, monkeypatch):
    s = fake_package(tmp_path, monkeypatch, b"data", published="1" * 40)
    with pytest.raises(BundledError) as e:
        s.ensure_runtime()
    assert e.value.code == "E7002"


def test_broken_package(tmp_path, monkeypatch):
    s = fake_package(tmp_path, monkeypatch, jar_bytes(tmp_path, {"README": b"no txz inside"}))
    with pytest.raises(BundledError) as e:
        s.ensure_runtime()
    assert e.value.code == "E7007"
    assert not (tmp_path / "runtime" / "postgres-99.1.0").exists()


def test_not_enough_disk(tmp_path, monkeypatch):
    s = fake_package(tmp_path, monkeypatch, b"x")
    monkeypatch.setattr(bundled.shutil, "disk_usage", lambda p: SimpleNamespace(free=10 * 2**20))
    with pytest.raises(BundledError) as e:
        s.ensure_runtime()
    assert e.value.code == "E7003"


def test_no_package_for_version(tmp_path):
    with pytest.raises(BundledError) as e:
        server(tmp_path, version="98.0.0").ensure_runtime()
    assert e.value.code == "E7008"


def test_newer_data_than_programs(tmp_path):
    s = server(tmp_path)
    (s.data_dir / "99").mkdir(parents=True)
    (s.data_dir / "99" / "PG_VERSION").write_text("99\n")
    with pytest.raises(BundledError) as e:
        s.start()
    assert e.value.code == "E7009" and s.error is e.value


def test_no_free_port(tmp_path, monkeypatch):
    s = server(tmp_path)
    monkeypatch.setattr(bundled, "port_free", lambda port: False)
    with pytest.raises(BundledError) as e:
        s._start_cluster(tmp_path, tmp_path / "cluster")
    assert e.value.code == "E7004"


def test_port_taken_by_another_program(tmp_path):
    """A port in use is skipped; the saved port is tried first."""
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        port = busy.getsockname()[1]
        assert not bundled.port_free(port)
        s = server(tmp_path, port=port)
        s.data_dir.mkdir(parents=True)
        assert next(p for p in s._candidates() if bundled.port_free(p)) != port
        s.port_file.write_text(str(port + 3))
        assert s._candidates()[0] == port + 3


def test_password_generated_once(tmp_path):
    s = server(tmp_path)
    pw = s.password()
    assert len(pw) >= 24 and s.password() == pw


def test_runtime_outside_non_ascii_folder(tmp_path, monkeypatch):
    assert default_runtime_dir(tmp_path) == tmp_path / "runtime"
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "local"))
    assert default_runtime_dir(tmp_path / "Databáze") == tmp_path / "local" / "SQLTrainer" / "runtime"


def test_fallback_to_sqlite_is_announced(engine, monkeypatch, capsys):
    """When the bundled server fails, create_state uses SQLite and keeps the error (code) for the notice."""
    from app import state as state_mod
    from app.config import Config, DEFAULTS
    import copy

    class Failing:
        error = warning = notice = None

        def start(self):
            self.error = BundledError("E7001", "bundled.reason_download", "offline")
            raise self.error

    failing = Failing()
    monkeypatch.setattr(state_mod, "make_bundled", lambda cfg: failing)
    monkeypatch.setattr(state_mod, "sqlite_fallback", lambda cfg: engine)
    data = copy.deepcopy(DEFAULTS)
    data["database"]["engine"] = "bundled"
    st = state_mod.create_state(Config(data=data))
    assert st.engine is engine and st.bundled is failing and st.bundled.error.code == "E7001"
    assert st.engine_error is None                          # not the E1002 of an external server
    assert "E7001" in capsys.readouterr().err


def test_texts_for_all_reasons():
    """Every reason key used in bundled.py has a text in both languages."""
    import re
    import yaml
    root = Path(__file__).resolve().parent.parent
    keys = set(re.findall(r'"(bundled\.(?:reason|step)_\w+)"', (root / "app/db/bundled.py").read_text("utf-8")))
    assert len(keys) >= 12
    for lang in ("cs", "en"):
        texts = yaml.safe_load((root / "i18n" / f"{lang}.yaml").read_text("utf-8"))
        assert keys <= set(texts), (lang, keys - set(texts))


# ------------------------------------------------------------------ slow: a real server
needs_download = pytest.mark.skipif(os.environ.get("SQLTRAINER_TEST_BUNDLED") != "1",
                                    reason="real bundled PostgreSQL: set SQLTRAINER_TEST_BUNDLED=1 (downloads ~50 MB)")


@pytest.fixture(scope="module")
def runtime_cache(tmp_path_factory):
    return tmp_path_factory.mktemp("pg runtime")


def real(runtime: Path, data_root: Path, version: str = bundled.PG_VERSION, port: int = 54360) -> BundledServer:
    return BundledServer(runtime, data_root / "Databáze dir" / "postgres", version=version, port=port,
                         log=lambda line: None)


def connect(info):
    import psycopg
    return psycopg.connect(host=info.host, port=info.port, dbname=info.database, user=info.user,
                           password=info.password, autocommit=True)


@needs_download
def test_real_server_start_reuse_stop(runtime_cache, tmp_path):
    s = real(runtime_cache, tmp_path)
    info = s.start()
    try:
        with connect(info) as conn:
            assert conn.execute("SHOW lc_messages").fetchone()[0] == "C"
            assert conn.execute("SHOW listen_addresses").fetchone()[0] == "127.0.0.1"
            with pytest.raises(Exception, match="does not exist"):        # English messages
                conn.execute("SELECT * FROM no_such_table")
        again = real(runtime_cache, tmp_path).start()         # after a crash: the running server is reused
        assert again.port == info.port
        import psycopg
        with pytest.raises(psycopg.OperationalError):          # the password is required
            psycopg.connect(host="127.0.0.1", port=info.port, dbname="postgres", user="postgres",
                            password="wrong", connect_timeout=5)
    finally:
        s.stop()
    assert not (s.cluster() / "postmaster.pid").exists()
    (s.cluster() / "postmaster.pid").write_text("999999\n" + str(s.cluster()) + "\n0\n54360\n")   # stale
    info = s.start()
    s.stop()
    assert info.port == 54360


@needs_download
def test_real_engine_on_bundled_server(runtime_cache, tmp_path):
    """The application's PostgresEngine works on the bundled server (teaching schema, copies)."""
    from app.db.postgres_engine import PostgresEngine
    s = real(runtime_cache, tmp_path, port=54370)
    info = s.start()
    try:
        eng = PostgresEngine(host=info.host, port=info.port, database=info.database, user=info.user,
                             password=info.password, label="bundled")
        eng.initialize()
        assert eng.is_initialized() and eng.describe() == "bundled"
        copy = eng.example_copy("local", "dml.insert")
        eng.run("INSERT INTO customer (customer_n, name) VALUES (900, 'Test')", copy)
        assert eng.run("SELECT count(*) FROM customer WHERE customer_n = 900", copy)[0].rows == [(1,)]
    finally:
        s.stop()


@needs_download
def test_upgrade_major_version(runtime_cache, tmp_path):
    """Phase 3: data of PostgreSQL 18 move to 19 (user schemas only), the old cluster stays as 18.zaloha."""
    from app.db.postgres_engine import PostgresEngine
    old = real(runtime_cache, tmp_path, version="18.7.0", port=54380)
    info = old.start()
    try:
        eng = PostgresEngine(host=info.host, port=info.port, database=info.database, user=info.user,
                             password=info.password)
        eng.initialize()
        mine = eng.create_sandbox("local")
        eng.run("CREATE TABLE note (id int PRIMARY KEY, text varchar(20) COLLATE cs); "
                "INSERT INTO note VALUES (1, 'čaj'), (2, 'Žena')", mine)
        # objects a student may create in "my database": they all must survive the move
        eng.run("""
            CREATE TABLE tag (id serial PRIMARY KEY, note_id int REFERENCES note(id) ON DELETE CASCADE,
                              label text NOT NULL CHECK (length(label) > 0), n int GENERATED ALWAYS AS (id * 2) STORED);
            CREATE TABLE log (id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, msg text DEFAULT 'x');
            CREATE INDEX tag_label ON tag (lower(label));
            CREATE UNIQUE INDEX note_text ON note (text);
            CREATE SEQUENCE ticket START 100;
            SELECT nextval('ticket');
            CREATE VIEW note_tags AS SELECT n.text, t.label FROM note n JOIN tag t ON t.note_id = n.id;
            CREATE VIEW note_tags_count AS SELECT count(*) AS c FROM note_tags;
            CREATE MATERIALIZED VIEW note_mv AS SELECT id FROM note;
            CREATE FUNCTION log_tag() RETURNS trigger LANGUAGE plpgsql AS
              $$ BEGIN INSERT INTO log (msg) VALUES (NEW.label); RETURN NEW; END $$;
            CREATE TRIGGER tag_log AFTER INSERT ON tag FOR EACH ROW EXECUTE FUNCTION log_tag();
            INSERT INTO tag (note_id, label) VALUES (1, 'a'), (2, 'b');
            """, mine)
        copy = eng.example_copy("local", "dml.insert")
        eng.run("INSERT INTO customer (customer_n, name) VALUES (901, 'Nový')", copy)
        with connect(info) as conn:
            assert conn.execute("SHOW server_version").fetchone()[0].startswith("18")
    finally:
        old.stop()

    new = real(runtime_cache, tmp_path, port=54380)
    info = new.start()
    try:
        assert new.warning is None, (new.warning.key, new.warning.detail)
        assert new.notice == ("18", "19") and info.version == bundled.PG_VERSION
        with connect(info) as conn:
            assert conn.execute("SHOW server_version").fetchone()[0].startswith("19")
        eng = PostgresEngine(host=info.host, port=info.port, database=info.database, user=info.user,
                             password=info.password)
        assert eng.is_initialized()
        mine = eng.create_sandbox("local")
        assert eng.run("SELECT text FROM note ORDER BY text COLLATE cs", mine)[0].rows == [("čaj",), ("Žena",)]
        assert eng.run("SELECT * FROM note_tags_count", mine)[0].rows == [(2,)]
        assert eng.run("SELECT count(*) FROM note_mv", mine)[0].rows == [(2,)]
        # sequences continue, the trigger fires, generated / identity columns work, keys hold
        res = eng.run("INSERT INTO tag (note_id, label) VALUES (1, 'c') RETURNING id, n; "
                      "SELECT count(*) FROM log; SELECT nextval('ticket')", mine)
        assert res[0].rows == [(3, 6)] and res[1].rows == [(3,)] and res[2].rows == [(101,)]
        from app.db.engine import SQLError
        with pytest.raises(SQLError, match="foreign key"):
            eng.run("INSERT INTO tag (note_id, label) VALUES (99, 'x')", mine)
        with pytest.raises(SQLError, match="check constraint"):
            eng.run("INSERT INTO tag (note_id, label) VALUES (1, '')", mine)
        copy = eng.example_copy("local", "dml.insert", create=False)
        assert copy is not None
        assert eng.run("SELECT name FROM customer WHERE customer_n = 901", copy)[0].rows == [("Nový",)]
        assert eng.copy_stats("local").count == 1
    finally:
        new.stop()
    assert (new.data_dir / "18.zaloha" / "PG_VERSION").exists()
    assert not (new.data_dir / "18").exists()
    assert not (runtime_cache / "postgres-18.7.0").exists()       # programs of the old version removed


@needs_download
def test_upgrade_failure_keeps_old_version(runtime_cache, tmp_path, monkeypatch):
    """A failed move: nothing deleted, the old version runs, the warning has code E7011."""
    old = real(runtime_cache, tmp_path, version="18.7.0", port=54390)
    info = old.start()
    try:
        from app.db.postgres_engine import PostgresEngine
        eng = PostgresEngine(host=info.host, port=info.port, database=info.database, user=info.user,
                             password=info.password)
        eng.initialize()
        eng.run("CREATE TABLE keep_me (id int)", eng.create_sandbox("local"))
    finally:
        old.stop()
    new = real(runtime_cache, tmp_path, port=54390)
    monkeypatch.setattr(BundledServer, "_user_tables",
                        lambda self, port, _calls=[]: _calls.append(1) or ({"x": len(_calls)}))   # counts differ
    info = new.start()
    try:
        assert new.warning is not None and new.warning.code == "E7011"
        assert new.warning.key == "bundled.step_verify"
        assert info.version == "18.7.0" and new.notice is None
        assert (new.data_dir / "18" / "PG_VERSION").exists() and not (new.data_dir / "19").exists()
    finally:
        new.stop()


def test_transfer_refuses_unknown_objects(pg_engine):
    """Objects the move cannot copy (here a domain) stop it before anything is written (old version stays)."""
    import psycopg
    from app.db.pg_transfer import TransferError, check_supported
    params = pg_engine.params
    with psycopg.connect(**params, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS pytest_transfer CASCADE; CREATE SCHEMA pytest_transfer; "
                     "CREATE DOMAIN pytest_transfer.positive AS int CHECK (VALUE > 0)")
        try:
            with pytest.raises(TransferError, match="domain"):
                check_supported(conn, ["pytest_transfer"])
        finally:
            conn.execute("DROP SCHEMA pytest_transfer CASCADE")
