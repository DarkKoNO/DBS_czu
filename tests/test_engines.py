"""Switching between the databases and the SQLite fallback (docs/DB_PLAN.md, phase 6).

The external PostgreSQL is the server of SQLTRAINER_TEST_PG_* (usually the bundled one) used as if it were a
foreign server; without it those cases are skipped.
"""
from __future__ import annotations

import copy
import socket

import pytest

from app import state as state_mod
from app import tables
from app.auth import NoAuth
from app.config import DEFAULTS, Config
from app.content.loader import load_content
from app.ui.boxes import sqlite_diff_kind

from conftest import build_test_engine, pg_test_config

CONTENT = load_content()


def _prepare(engine, topic_id: str, example_id: str):
    topic = CONTENT.topics[topic_id]
    ex = next(e for e in topic.examples if e.id == example_id)
    return tables.prepare_topic(engine, engine.pristine(), type(topic)(
        id=topic.id, group=topic.group, title=topic.title, examples=[ex]))[0]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_switch_to_external_postgres_and_back(sqlite_engine):
    """Settings → external PostgreSQL (test, initialize, use) and back to SQLite: the pages follow the engine."""
    cfg = pg_test_config("pg_external")
    if cfg is None:
        pytest.skip("needs SQLTRAINER_TEST_PG_*")
    st = state_mod.AppState(cfg, sqlite_engine, CONTENT, NoAuth())
    on_sqlite = _prepare(st.engine, "indexes", "index-search")
    assert "EXPLAIN QUERY PLAN" in on_sqlite.example.sql          # the SQLite version (sqlite.sql)

    external = build_test_engine("pg_external")         # as Settings: test the connection, initialize, use
    assert "PostgreSQL" in external.test_connection()
    assert external.is_initialized()
    st.switch_engine(external)
    assert st.engine.name == "postgres" and st.engine_error is None
    on_pg = _prepare(st.engine, "indexes", "index-search")
    assert "EXPLAIN (COSTS OFF)" in on_pg.example.sql
    assert any("Index" in str(r[0]) for r in on_pg.result.rows), on_pg.result.rows
    tx = _prepare(st.engine, "commit-rollback", "tx-lock")
    assert any(r.waited_until for r in tx.timeline)                      # really waits for the lock

    st.switch_engine(sqlite_engine)
    back = _prepare(st.engine, "indexes", "index-search")
    assert "EXPLAIN QUERY PLAN" in back.example.sql and back.result.error is None


def test_external_postgres_not_reachable_falls_back_to_sqlite(sqlite_engine, monkeypatch, capsys):
    """External server down at start: SQLite, with the error kept for the notice (E1002) and printed."""
    data = copy.deepcopy(DEFAULTS)
    data["database"].update(engine="postgres", pg_host="127.0.0.1", pg_port=_free_port(),
                            pg_database="nothing", pg_user="nobody")
    monkeypatch.setattr(state_mod, "sqlite_fallback", lambda cfg: sqlite_engine)
    st = state_mod.create_state(Config(data=data, pg_password="x"))
    assert st.engine is sqlite_engine
    assert st.engine_error and st.engine_error.startswith("postgres:")
    assert "using SQLite" in capsys.readouterr().err


def test_bundled_engine_is_built_like_the_application():
    """pg_bundled in the tests goes through build_engine's bundled path (server info → engine, initialize)."""
    if pg_test_config("pg_bundled") is None:
        pytest.skip("needs SQLTRAINER_TEST_PG_*")
    eng = build_test_engine("pg_bundled")
    assert eng.name == "postgres" and eng.is_initialized()
    assert "PostgreSQL test" in eng.describe()


@pytest.mark.parametrize("engine_name", ["sqlite", "postgres"])
def test_red_frames_only_on_sqlite(engine_name):
    """On the SQLite fallback every item with sqlite.diff shows the red frame; on PostgreSQL none does (only
    the neutral note of the items that run only on SQLite)."""
    items = [ex for t in CONTENT.topics.values() for ex in [*t.examples, *t.exercises]]
    with_diff = [ex for ex in items if ex.sqlite is not None]
    assert len(with_diff) >= 20
    kinds = {ex.id: sqlite_diff_kind(engine_name, ex) for ex in with_diff}
    if engine_name == "sqlite":
        assert set(kinds.values()) == {"frame"}
    else:
        assert "frame" not in kinds.values()
        assert {i for i, k in kinds.items() if k == "note"} == {ex.id for ex in with_diff if ex.engines == ["sqlite"]}
    assert all(sqlite_diff_kind(engine_name, ex) is None for ex in items if ex.sqlite is None)


@pytest.mark.parametrize("with_data", [True, False])
def test_load_datasets_into_own_database(any_engine, any_sandbox, with_data):
    """My database: wipe and load chosen sample databases (SQLite and both PostgreSQL kinds)."""
    any_engine.load_datasets(any_sandbox, ["hospital"], with_data=with_data)
    names = {t.name for t in any_engine.tables(any_sandbox)}
    assert "pat" in names and "movie" not in names
    count = tables.last_rows(any_engine.run("SELECT COUNT(*) FROM pat", any_sandbox)).rows[0][0]
    assert (count > 0) == with_data
    any_engine.load_datasets(any_sandbox, [])                  # an empty database
    assert any_engine.tables(any_sandbox) == []
