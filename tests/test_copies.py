"""Lasting copies of examples / exercises (docs/DB_PLAN.md, phase 1) on SQLite and PostgreSQL.

PostgreSQL runs only with SQLTRAINER_TEST_PG_* (see conftest.pg_engine), otherwise those cases are skipped.
"""
from __future__ import annotations

import os
import time
import uuid
from pathlib import Path

import pytest

from app import checker, copies
from app.db.engine import SQLError
from app.db.sqlite_engine import SQLiteEngine

INSERT = "INSERT INTO customer (customer_n, name) VALUES (900, 'Test Copy')"
COUNT = "SELECT COUNT(*) FROM customer WHERE customer_n = 900"


@pytest.fixture(params=["sqlite", "postgres"])
def eng(request, tmp_path):
    if request.param == "sqlite":
        return SQLiteEngine(tmp_path / "cinema.db", tmp_path / "sandboxes")
    return request.getfixturevalue("pg_engine")


@pytest.fixture()
def user(eng):
    uid = "t" + uuid.uuid4().hex[:8]
    yield uid
    eng.drop_sandbox(uid)


def _count(eng, sb) -> int:
    return eng.run(COUNT, sb)[0].rows[0][0]


def test_copy_is_lazy(eng, user):
    assert eng.example_copy(user, "dml.insert-customer", create=False) is None
    assert eng.copy_stats(user).count == 0
    copy = eng.example_copy(user, "dml.insert-customer")
    assert copy.copy_key == "dml.insert-customer" and not copy.pristine
    assert eng.example_copy(user, "dml.insert-customer", create=False) == copy
    assert eng.copy_stats(user).count == 1 and eng.copy_stats(user).bytes > 0


def test_changes_stay_between_runs(eng, user):
    copy = eng.example_copy(user, "dml.insert-customer")
    eng.run(INSERT, copy)
    assert _count(eng, copy) == 1
    with pytest.raises(SQLError):                    # the second INSERT: duplicate key
        eng.run(INSERT, copy)
    assert _count(eng, eng.pristine()) == 0          # the teaching database is untouched
    other = eng.example_copy(user, "dml.other")      # every example has its own copy
    assert _count(eng, other) == 0


def test_commit_in_live_session_stays(eng, user):
    copy = eng.example_copy(user, "tcl.commit")
    s = eng.open_session(copy)
    try:
        s.run("BEGIN")
        s.run(INSERT)
        s.run("COMMIT")
    finally:
        s.close()
    assert _count(eng, copy) == 1


def test_reset_copy(eng, user):
    copy = eng.example_copy(user, "dml.insert-customer")
    eng.run(INSERT + ";\nCREATE TABLE mine (x INT)", copy)
    eng.reset_copy(copy)
    assert _count(eng, copy) == 0
    assert "mine" not in {t.name for t in eng.tables(copy)}


def test_copy_reappears_after_cleanup(eng, user):
    """A page keeps its handle; a copy deleted meanwhile is made again on the next run."""
    copy = eng.example_copy(user, "dml.insert-customer")
    eng.drop_copies(user)
    assert eng.example_copy(user, "dml.insert-customer", create=False) is None
    eng.run(INSERT, copy)
    assert _count(eng, copy) == 1


def test_check_uses_original_data(eng, user, content):
    """Check runs on the original data even if the student's copy was changed."""
    ex = next(ex for _, ex in content.exercises() if ex.type != "quiz" and ex.language == "sql"
              and (ex.engines is None or eng.name in ex.engines) and "customer" in ex.solution.lower()
              and ex.solution.lstrip().upper().startswith("SELECT"))
    copy = eng.example_copy(user, copies.exercise_key(ex.id))
    eng.run("UPDATE customer SET name = 'Changed'; " + INSERT, copy)
    assert checker.check(eng, eng.pristine(), ex, ex.solution).ok


def test_drop_copies_and_account(eng, user):
    eng.example_copy(user, "a.one")
    eng.example_copy(user, "a.two")
    mine = eng.create_sandbox(user)
    stats = eng.drop_copies(user)
    assert stats.count == 2 and stats.bytes > 0
    assert eng.copy_stats(user).count == 0
    eng.example_copy(user, "a.one")
    eng.drop_sandbox(user)                          # account deleted: my database and copies
    assert eng.copy_stats(user).count == 0
    assert eng.example_copy(user, "a.one", create=False) is None
    assert mine.location                            # (my database is dropped too; recreated on use)


def _age(eng, copy, days: float) -> None:
    """Pretend the copy was last used `days` ago."""
    if eng.name == "sqlite":
        t = time.time() - days * 86400
        os.utime(copy.location, (t, t))
    else:
        with eng._conn() as conn:
            conn.execute(f"UPDATE {eng._meta}.copy_usage SET last_used = now() - interval '{days} days' "
                         "WHERE schema_name = %s", (copy.location,))
            conn.commit()


def test_cleanup_by_age(eng, user):
    old = eng.example_copy(user, "c.old")
    new = eng.example_copy(user, "c.new")
    busy = eng.example_copy(user, "c.busy")
    for c in (old, busy):
        _age(eng, c, 10)
    session = eng.open_session(busy)                # open in the console: spared (opening counts as use,
    _age(eng, busy, 10)                             # so age it again)
    try:
        assert eng.cleanup_copies(0).count == 0     # 0 = never
        stats = eng.cleanup_copies(7)
    finally:
        session.close()
    assert stats.count == 1
    assert eng.example_copy(user, "c.old", create=False) is None
    assert eng.example_copy(user, "c.new", create=False) is not None
    assert eng.example_copy(user, "c.busy", create=False) is not None
    assert new.copy_key == "c.new"


def test_run_records_use(eng, user):
    copy = eng.example_copy(user, "c.used")
    _age(eng, copy, 10)
    eng.run("SELECT 1", copy)                       # reading counts as use too
    assert eng.cleanup_copies(7).count == 0


def test_long_key(eng, user):
    key = "a-very-long-topic-name-with-many-words." + "x" * 150
    copy = eng.example_copy(user, key)
    eng.run(INSERT, copy)
    assert _count(eng, copy) == 1
    if eng.name == "postgres":
        assert len(copy.location) <= 63
        # two keys differing only in characters a schema name cannot hold get different copies
        assert eng.copy_schema(user, "a.b-c") != eng.copy_schema(user, "a.b_c")


def test_sqlite_copies_in_data_dir(tmp_path):
    """No %TEMP%: copies live in data/sandboxes/<user>/<key>.db (portable with data/)."""
    eng = SQLiteEngine(tmp_path / "cinema.db", tmp_path / "sandboxes")
    copy = eng.example_copy("local", "dml.insert-customer")
    assert Path(copy.location) == tmp_path / "sandboxes" / "local" / "dml.insert-customer.db"
    assert not list((tmp_path / "sandboxes").rglob("*.tmp"))
    (tmp_path / "sandboxes" / "local__tx.db").write_bytes(b"")     # throw-away copy of an older version
    eng.cleanup_copies(7)
    assert not (tmp_path / "sandboxes" / "local__tx.db").exists()


class _Site(dict):
    def set(self, key, value):
        self[key] = value


class _State:
    def __init__(self, engine, web: bool):
        self.engine = engine
        self.site = _Site()
        self.multi_user = web
        self.config = type("C", (), {"is_web": web, "limits": {}})()


def test_cleanup_policy(tmp_path):
    eng = SQLiteEngine(tmp_path / "cinema.db", tmp_path / "sandboxes")
    assert copies.max_age_days(_State(eng, True)) == 7 and copies.max_age_days(_State(eng, False)) == 0
    state = _State(eng, False)
    copy = eng.example_copy("local", "c.old")
    _age(eng, copy, 3)
    assert copies.cleanup(state).count == 0                 # local default: never
    state.site[copies.KEY_DAYS] = 2
    assert copies.cleanup(state).count == 1
    assert state.site[copies.KEY_LAST]["count"] == 1
    assert copies.format_size(1536) == "1.5 kB"
