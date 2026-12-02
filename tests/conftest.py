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
def engine(tmp_path_factory):
    base = tmp_path_factory.mktemp("db")
    return SQLiteEngine(base / "cinema.db", base / "sandboxes", timeout_s=5, max_rows=500)


@pytest.fixture()
def sandbox(engine, request):
    sb = engine.create_sandbox("t_" + request.node.name[:40].replace("[", "_").replace("]", "_"))
    yield sb
    Path(sb.location).unlink(missing_ok=True)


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
