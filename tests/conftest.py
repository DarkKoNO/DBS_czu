from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.content.loader import load_content  # noqa: E402
from app.db.sqlite_engine import SQLiteEngine  # noqa: E402


@pytest.fixture(scope="session")
def content():
    return load_content()


@pytest.fixture(scope="session")
def sqlite_engine(tmp_path_factory):
    base = tmp_path_factory.mktemp("db")
    return SQLiteEngine(base / "cinema.db", base / "sandboxes", timeout_s=5, max_rows=500)


@pytest.fixture(scope="session")
def engine(sqlite_engine):
    """SQLite (tests of SQLite itself); a test module may override it with `any_engine`."""
    return sqlite_engine


@pytest.fixture()
def sandbox(engine, request):
    sb = engine.create_sandbox("t_" + request.node.name[:40].replace("[", "_").replace("]", "_"))
    yield sb
    Path(sb.location).unlink(missing_ok=True)


# ------------------------------------------------------------------ all three databases (DB_PLAN phase 6)
# sqlite: the fallback; pg_bundled: the engine built as for the bundled server; pg_external: built from the
# settings of an external server. Both PostgreSQL kinds use the server of SQLTRAINER_TEST_PG_* (usually the
# bundled one, `python tools/pg_server.py env`), each in its own schema, and are skipped without it.
ENGINE_KINDS = ["sqlite", "pg_bundled", "pg_external"]


def pg_test_config(kind: str):
    """Config of a PostgreSQL engine kind for the test server (None when SQLTRAINER_TEST_PG_* is not set)."""
    import copy
    from app.config import DEFAULTS, Config
    host = os.environ.get("SQLTRAINER_TEST_PG_HOST")
    if not host:
        return None
    data = copy.deepcopy(DEFAULTS)
    db = data["database"]
    db.update(engine="bundled" if kind == "pg_bundled" else "postgres", pg_host=host,
              pg_port=int(os.environ.get("SQLTRAINER_TEST_PG_PORT", 5432)),
              pg_database=os.environ.get("SQLTRAINER_TEST_PG_DATABASE", "postgres"),
              pg_user=os.environ.get("SQLTRAINER_TEST_PG_USER", "postgres"),
              pg_schema=f"sql_trainer_t_{kind.removeprefix('pg_')}")
    data["limits"].update(query_timeout_s=5, max_rows=500)
    return Config(data=data, pg_password=os.environ.get("SQLTRAINER_TEST_PG_PASSWORD", ""))


class FakeBundled:
    """Stands in for BundledServer: the 'bundled' server is the test server (build_engine's bundled path)."""

    def __init__(self, cfg) -> None:
        self.cfg = cfg
        self.error = self.warning = self.notice = None
        self.info = None

    def start(self):
        from app.db.bundled import ServerInfo
        db = self.cfg.database
        self.info = ServerInfo(db["pg_host"], int(db["pg_port"]), db["pg_database"], db["pg_user"],
                               self.cfg.pg_password, "test")
        return self.info

    def stop(self) -> None:
        pass


def build_test_engine(kind: str):
    from app.state import build_engine
    cfg = pg_test_config(kind)
    if cfg is None:
        pytest.skip(f"{kind}: needs SQLTRAINER_TEST_PG_HOST/PORT/DATABASE/USER/PASSWORD")
    return build_engine(cfg, FakeBundled(cfg) if kind == "pg_bundled" else None)


@pytest.fixture(scope="session", params=ENGINE_KINDS)
def any_engine(request):
    """The same test on SQLite, on the bundled and on an external PostgreSQL."""
    if request.param == "sqlite":
        return request.getfixturevalue("sqlite_engine")
    return build_test_engine(request.param)


@pytest.fixture(scope="session")
def any_shared_sandbox(any_engine):
    """One sandbox for many read-only tests (e.g. exercise checks, which roll back)."""
    sb = any_engine.create_sandbox("t_shared")
    yield sb
    any_engine.drop_sandbox("t_shared")


@pytest.fixture()
def any_sandbox(any_engine, request):
    user = "t_" + "".join(c if c.isalnum() else "_" for c in request.node.name)[:40].lower()
    sb = any_engine.create_sandbox(user)
    yield sb
    any_engine.drop_sandbox(user)


@pytest.fixture(scope="session")
def pg_engine():
    """PostgreSQL engine if SQLTRAINER_TEST_PG_* is configured, else skip."""
    host = os.environ.get("SQLTRAINER_TEST_PG_HOST")
    if not host:
        pytest.skip("PostgreSQL tests need SQLTRAINER_TEST_PG_HOST/PORT/DATABASE/USER/PASSWORD")
    from app.db.postgres_engine import PostgresEngine
    eng = PostgresEngine(host=host, port=int(os.environ.get("SQLTRAINER_TEST_PG_PORT", 5432)),
                         database=os.environ.get("SQLTRAINER_TEST_PG_DATABASE", "postgres"),
                         user=os.environ.get("SQLTRAINER_TEST_PG_USER", "postgres"),
                         password=os.environ.get("SQLTRAINER_TEST_PG_PASSWORD", ""),
                         schema="sql_trainer_test")
    eng.initialize()
    return eng
