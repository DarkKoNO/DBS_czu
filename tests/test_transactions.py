"""Transactions: emulated TCL in rolled-back runs, live sessions A / B, scenarios."""
from __future__ import annotations

import pytest

from app import tables
from app.content.model import Step
from app.db.engine import SQLError, TclEmulator


# the same tests on SQLite, the bundled and an external PostgreSQL (conftest.any_engine)
@pytest.fixture()
def engine(any_engine):
    return any_engine


@pytest.fixture()
def sandbox(any_sandbox):
    return any_sandbox


def _count(engine, sandbox, table="reservation"):
    return tables.last_rows(engine.run(f"SELECT COUNT(*) FROM {table}", sandbox)).rows[0][0]


def test_emulator_maps_transaction_boundaries():
    t = TclEmulator()
    assert t.translate("BEGIN;") == ["SAVEPOINT _st_tx"]
    assert t.translate("SAVEPOINT a") == ["SAVEPOINT a"]
    assert t.translate("ROLLBACK TO SAVEPOINT a") == ["ROLLBACK TO SAVEPOINT a"]
    assert t.translate("ROLLBACK") == ["ROLLBACK TO SAVEPOINT _st_tx", "RELEASE SAVEPOINT _st_tx"]
    assert t.translate("COMMIT") == []            # no open transaction any more


def test_rollback_in_checked_run_really_undoes(engine, sandbox):
    res = engine.run("BEGIN; DELETE FROM reservation; ROLLBACK; SELECT COUNT(*) FROM reservation;",
                     sandbox, rollback=True)
    assert tables.last_rows(res).rows[0][0] == 6


def test_commit_in_checked_run_stores_nothing(engine, sandbox):
    engine.run("BEGIN; DELETE FROM reservation; COMMIT;", sandbox, rollback=True)
    assert _count(engine, sandbox) == 6


def test_savepoint_in_checked_run(engine, sandbox):
    res = engine.run("BEGIN; DELETE FROM reservation WHERE customer_n = 101; SAVEPOINT s; "
                     "DELETE FROM reservation; ROLLBACK TO SAVEPOINT s; COMMIT; "
                     "SELECT COUNT(*) FROM reservation;", sandbox, rollback=True)
    assert tables.last_rows(res).rows[0][0] == 5
    assert _count(engine, sandbox) == 6


def test_live_sessions_keep_transaction_between_runs(engine, sandbox):
    a, b = engine.open_session(sandbox), engine.open_session(sandbox)
    try:
        a.run("BEGIN")
        a.run("DELETE FROM reservation")
        assert a.in_transaction
        assert tables.last_rows(a.run("SELECT COUNT(*) FROM reservation")).rows[0][0] == 0
        assert tables.last_rows(b.run("SELECT COUNT(*) FROM reservation")).rows[0][0] == 6
        if engine.name == "postgres":       # PostgreSQL would wait for the row lock (30 s): give up sooner
            b.run("SET lock_timeout = '300ms'")
        with pytest.raises(SQLError) as e:
            b.run("DELETE FROM reservation WHERE customer_n = 101")
        assert e.value.locked
        a.run("ROLLBACK")
        assert not a.in_transaction
    finally:
        a.close()
        b.close()
    assert _count(engine, sandbox) == 6


def test_closing_a_session_rolls_back(engine, sandbox):
    a = engine.open_session(sandbox)
    a.run("BEGIN; DELETE FROM reservation;")
    a.close()
    assert _count(engine, sandbox) == 6


def test_scenario_uses_two_real_connections(engine):
    steps = [Step("A", "BEGIN;"), Step("A", "UPDATE rental SET price = 100 WHERE copy_n = 2;"),
             Step("B", "SELECT price FROM rental WHERE copy_n = 2;"), Step("A", "COMMIT;"),
             Step("B", "SELECT price FROM rental WHERE copy_n = 2;")]
    out = tables.run_scenario(engine, steps)
    assert out[2].data.rows[0][0] == 80
    assert out[4].data.rows[0][0] == 100
    # the scenario never touches the pristine database
    assert tables.last_rows(engine.run("SELECT price FROM rental WHERE copy_n = 2", engine.pristine())).rows[0][0] == 80
