from __future__ import annotations

import pytest

from app import checker
from app.content.model import Exercise


# the same tests on SQLite, the bundled and an external PostgreSQL (conftest.any_engine)
@pytest.fixture()
def engine(any_engine):
    return any_engine


@pytest.fixture()
def sandbox(any_sandbox):
    return any_sandbox


def ex(solution, check="unordered", check_query=None):
    return Exercise(id="x", task={"en": "x"}, solution=solution, check=check, check_query=check_query)


def test_compare_basic():
    assert checker.compare([(1, "a"), (2, "b")], [(2, "b"), (1, "a")], 2, 2, ordered=False).ok
    r = checker.compare([(1, "a"), (2, "b")], [(2, "b"), (1, "a")], 2, 2, ordered=True)
    assert not r.ok and r.code == "check.order"


def test_compare_numbers_normalized():
    assert checker.compare([(80,)], [(80.0,)], 1, 1, ordered=False).ok


def test_compare_messages():
    assert checker.compare([(1,), (2,), (3,)], [(1,)], 1, 1, False).params == {"n": 2}
    r = checker.compare([(1,)], [(1,), (2,)], 1, 1, False)
    assert r.code == "check.missing_rows" and r.missing_rows == [(2.0,)]
    r = checker.compare([(1,)], [(2,)], 1, 1, False)
    assert r.code == "check.different_rows"
    r = checker.compare([(1, 2)], [(1,)], 2, 1, False)
    assert r.code == "check.columns" and r.params == {"got": 2, "expected": 1}


def test_duplicates_matter():
    r = checker.compare([("Frič M.",), ("Frič M.",)], [("Frič M.",)], 1, 1, False)
    assert r.code == "check.more_rows"


def test_check_with_aliases_and_errors(engine, sandbox):
    e = ex("SELECT DISTINCT year FROM movie ORDER BY year DESC;", "ordered")
    assert checker.check(engine, sandbox, e, "select distinct year as y from movie order by 1 desc").ok
    assert checker.check(engine, sandbox, e, "SELECT DISTINCT year FROM movie ORDER BY year").code == "check.order"
    assert checker.check(engine, sandbox, e, "SELECT year FROM movie ORDER BY year DESC").code == "check.more_rows"
    r = checker.check(engine, sandbox, e, "SELEC year FROM movie")
    assert r.code == "check.error" and "syntax" in r.error
    assert checker.check(engine, sandbox, e, "").code == "check.empty"
    assert checker.check(engine, sandbox, e, "CREATE TABLE t(x INT)").code == "check.no_table"


def test_check_does_not_change_data(engine, sandbox):
    e = ex("SELECT COUNT(*) FROM movie", check_query=None)
    checker.check(engine, sandbox, e, "DELETE FROM movie_cast; SELECT COUNT(*) FROM movie")
    left = engine.run("SELECT COUNT(*) FROM movie_cast", sandbox)[0].rows[0][0]
    assert left == 9


def test_dml_check_query(engine, sandbox):
    e = ex("INSERT INTO cinema VALUES ('Kino X', 'Praha 9', NULL);",
           check_query="SELECT * FROM cinema ORDER BY name_c")
    assert checker.check(engine, sandbox, e, "INSERT INTO cinema (name_c, address) VALUES ('Kino X', 'Praha 9')").ok
    assert not checker.check(engine, sandbox, e, "INSERT INTO cinema VALUES ('Kino Y', 'Praha 9', NULL)").ok
    # nothing stayed in the sandbox
    assert engine.run("SELECT COUNT(*) FROM cinema", sandbox)[0].rows[0][0] == 4
