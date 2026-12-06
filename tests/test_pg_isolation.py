"""Isolation of users on PostgreSQL: own roles, no access to others' schemas, timeout that cannot be switched off.

Runs only with SQLTRAINER_TEST_PG_* (see conftest.pg_engine); the database user must be a superuser or have
CREATEROLE (the bundled server: python tools/pg_server.py start).
"""
from __future__ import annotations

import time

import pytest

from app.db.engine import SQLError, first_keyword, is_tcl


# ---------------------------------------------------------------- without a server
@pytest.mark.parametrize("sql, keyword", [
    ("COMMIT", "COMMIT"),
    ("-- it's\nCOMMIT", "COMMIT"),
    ("/* a /* nested */ comment */ commit", "COMMIT"),
    ("  -- one\n  -- two's\n  END", "END"),
    ("SELECT 1 -- COMMIT", "SELECT"),
    ("-- only a comment", ""),
])
def test_first_keyword_skips_comments(sql, keyword):
    assert first_keyword(sql) == keyword


def test_hidden_commit_is_tcl():
    assert is_tcl("-- don't forget\nCOMMIT")


# ---------------------------------------------------------------- with a server
@pytest.fixture()
def eng(pg_engine):
    if not pg_engine.isolated:
        pytest.skip(f"the test server does not allow isolation: {pg_engine.isolation_problem}")
    return pg_engine


def test_users_have_own_roles(eng):
    a = eng.create_sandbox("iso_a")
    with eng._conn() as conn:
        owner = conn.execute("SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = %s",
                             (a.location,)).fetchone()[0]
        pristine_owner = conn.execute("SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = %s",
                                      (eng.schema,)).fetchone()[0]
    assert owner == eng.user_role("iso_a")
    assert pristine_owner == eng.teach_role
    who = eng.run("SELECT current_user, session_user", a)[0].rows[0]
    assert who == (eng.user_role("iso_a"),) * 2


def test_no_access_to_other_users(eng):
    a = eng.create_sandbox("iso_a")
    b = eng.create_sandbox("iso_b")
    with pytest.raises(SQLError, match="permission denied"):
        eng.run(f"SELECT * FROM {b.location}.movie", a)
    with pytest.raises(SQLError, match="permission denied|must be owner"):
        eng.run(f"DROP SCHEMA {b.location} CASCADE", a)
    with pytest.raises(SQLError, match="permission denied"):
        eng.run(f"SELECT * FROM {eng.schema}_meta.copy_usage", a)
    with pytest.raises(SQLError):
        eng.run(f"SET ROLE {eng.user_role('iso_b')}", a)
    assert eng.run("SELECT count(*) FROM movie", b)[0].rows[0][0] > 0


def test_teaching_database_cannot_be_changed(eng):
    a = eng.create_sandbox("iso_a")
    with pytest.raises(SQLError, match="permission denied|must be owner"):
        eng.run(f"DROP SCHEMA {eng.schema} CASCADE", a)
    with pytest.raises(SQLError, match="permission denied"):
        eng.run(f"DELETE FROM {eng.schema}.movie", a)
    # a COMMIT hidden behind a comment with a quote is emulated, the change is rolled back
    eng.run("CREATE TABLE iso_leak (a int);\n-- it's\nCOMMIT;", eng.pristine())
    with eng._conn() as conn:
        leaked = conn.execute("SELECT to_regclass(%s)", (f"{eng.schema}.iso_leak",)).fetchone()[0]
    assert leaked is None
    with pytest.raises(SQLError, match="ends the transaction"):
        eng.run("ABORT", eng.pristine())


def test_timeout_cannot_be_switched_off(eng):
    a = eng.create_sandbox("iso_a")
    old = eng.timeout_s
    eng.timeout_s = 1
    try:
        start = time.monotonic()
        with pytest.raises(SQLError) as err:
            eng.run("SET statement_timeout = 0; SELECT pg_sleep(30)", a)
        assert err.value.timeout
        assert time.monotonic() - start < 10
    finally:
        eng.timeout_s = old


def test_user_code_never_runs_as_the_application(eng):
    """A view calling a function that tries to raise its own rights: the application counts the rows of
    the view (table list) on the user's connection, so the function gets no more rights than the user."""
    a = eng.create_sandbox("iso_a")
    role = eng.user_role("iso_a")
    eng.run(f"""
        CREATE OR REPLACE FUNCTION escalate() RETURNS int LANGUAGE plpgsql AS $$
        BEGIN
            BEGIN
                EXECUTE 'RESET ROLE';
                EXECUTE 'ALTER ROLE {role} SUPERUSER';
            EXCEPTION WHEN OTHERS THEN NULL;
            END;
            RETURN 1;
        END $$;
        CREATE OR REPLACE VIEW trap AS SELECT escalate() AS x;
    """, a)
    eng.tables(a)
    from app.db.engine import ResetKind
    eng.reset(a, ResetKind.DATA)
    with eng._conn() as conn:
        assert conn.execute("SELECT rolsuper FROM pg_roles WHERE rolname = %s", (role,)).fetchone()[0] is False
    eng.reset(a, ResetKind.OWN_OBJECTS)


def test_schema_of_the_application_is_handed_over(eng):
    """A schema made before isolation (owned by the application) goes to the user's role on first use."""
    schema = eng.sandbox_schema("iso_old")
    with eng._conn() as conn:
        conn.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        conn.execute(f"CREATE SCHEMA {schema}")
        conn.execute(f"CREATE TABLE {schema}.t (id serial PRIMARY KEY, a int)")
        conn.execute(f"CREATE VIEW {schema}.v AS SELECT * FROM {schema}.t")
        conn.commit()
    eng._owner_checked.discard(schema)
    from app.db.engine import Sandbox
    sb = Sandbox("iso_old", schema)
    eng.run("INSERT INTO t (a) VALUES (1); SELECT * FROM v", sb)
    with eng._conn() as conn:
        owners = {r[0] for r in conn.execute(
            "SELECT pg_get_userbyid(c.relowner) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = %s", (schema,))}
    assert owners == {eng.user_role("iso_old")}
    eng.drop_sandbox("iso_old")


def test_drop_sandbox_drops_the_role(eng):
    eng.create_sandbox("iso_gone")
    eng.example_copy("iso_gone", "some-example")
    eng.drop_sandbox("iso_gone")
    with eng._conn() as conn:
        assert conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s",
                            (eng.user_role("iso_gone"),)).fetchone() is None
        assert conn.execute("SELECT 1 FROM pg_namespace WHERE nspname LIKE %s",
                            (eng.sandbox_schema("iso_gone") + "%",)).fetchone() is None


def test_example_copy_belongs_to_the_user(eng):
    copy = eng.example_copy("iso_a", "iso-example")
    eng.run("INSERT INTO cinema (name_c, address) VALUES ('iso', 'x')", copy)
    with eng._conn() as conn:
        owner = conn.execute("SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = %s",
                             (copy.location,)).fetchone()[0]
    assert owner == eng.user_role("iso_a")
    eng.reset_copy(copy)
    assert eng.run("SELECT count(*) FROM cinema WHERE name_c = 'iso'", copy)[0].rows[0][0] == 0


def test_rename_user_moves_data_to_the_new_role(eng):
    """One user -> the first administrator (more users switched on): schemas, copies and ownership move."""
    for uid in ("iso_local", "iso_u77"):
        eng.drop_sandbox(uid)
    mine = eng.create_sandbox("iso_local")
    eng.run("CREATE TABLE kept (a int); INSERT INTO kept VALUES (7)", mine)
    copy = eng.example_copy("iso_local", "iso-rename")
    eng.run("INSERT INTO cinema (name_c, address) VALUES ('ren', 'x')", copy)
    eng.rename_user("iso_local", "iso_u77")
    new_mine = eng.create_sandbox("iso_u77")
    assert eng.run("SELECT a FROM kept", new_mine)[0].rows == [(7,)]
    new_copy = eng.example_copy("iso_u77", "iso-rename", create=False)
    assert new_copy is not None
    assert eng.run("SELECT count(*) FROM cinema WHERE name_c = 'ren'", new_copy)[0].rows[0][0] == 1
    assert eng.copy_stats("iso_u77").count == 1 and eng.copy_stats("iso_local").count == 0
    with eng._conn() as conn:
        assert conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s",
                            (eng.user_role("iso_local"),)).fetchone() is None
        owner = conn.execute("SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = %s",
                             (new_copy.location,)).fetchone()[0]
    assert owner == eng.user_role("iso_u77")
    eng.drop_sandbox("iso_u77")
