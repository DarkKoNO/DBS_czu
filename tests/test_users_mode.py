"""More users: e-mail, teacher of a student, switching more users on / off, moving the one user's data."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from app import users_mode
from app.accounts import AccountError, AccountStore
from app.auth import NoAuth
from app.config import Config
from app.db.sqlite_engine import SQLiteEngine
from app.site_settings import SiteSettings
from app.state import AppState


def err(fn, *a, **kw) -> str:
    with pytest.raises((AccountError, users_mode.UsersModeError)) as e:
        fn(*a, **kw)
    return e.value.key


# ---------------------------------------------------------------- accounts: e-mail and teacher
@pytest.fixture()
def store(tmp_path):
    return AccountStore(tmp_path / "app.db")


def test_email_required_unique_and_login(store):
    assert err(store.create, "anna", "heslo-1234") == "accounts.err.email_required"
    assert err(store.create, "anna", "heslo-1234", email="neni-email") == "accounts.err.bad_email"
    a = store.create("anna", "heslo-1234", email="Anna@X.cz")
    assert err(store.create, "bara", "heslo-1234", email="anna@x.cz") == "accounts.err.email_exists"
    assert store.authenticate("anna@x.CZ", "heslo-1234").id == a.id        # login with the e-mail
    b = store.create("bara", "heslo-1234", email="bara@x.cz")
    assert err(store.update, b.id, email="ANNA@x.cz") == "accounts.err.email_exists"
    assert store.update(b.id, email="bara2@x.cz").email == "bara2@x.cz"


def test_generated_admin_may_have_no_email(store):
    name, _ = store.ensure_admin()
    assert store.by_name(name).email == ""


def test_teacher_of_students(store):
    admin = store.create("boss", "heslo-1234", role="admin", email="boss@x.cz")
    teacher = store.create("ucitel", "heslo-1234", role="teacher", email="u@x.cz")
    s1 = store.create("s1", "heslo-1234", email="s1@x.cz")                  # default: the first admin
    s2 = store.create("s2", "heslo-1234", email="s2@x.cz", teacher_id=teacher.id)
    assert s1.teacher_id == admin.id and s2.teacher_id == teacher.id
    assert err(store.create, "s3", "heslo-1234", email="s3@x.cz", teacher_id=s1.id) == "accounts.err.bad_teacher"
    assert [a.username for a in store.list_accounts(teacher_id=teacher.id)] == ["s2"]
    assert {t.username for t in store.teachers()} == {"boss", "ucitel"}
    store.update(s1.id, teacher_id=teacher.id)
    assert {a.username for a in store.list_accounts(teacher_id=teacher.id)} == {"s1", "s2"}
    # the teacher leaves: the students go to the first administrator
    store.delete(teacher.id)
    assert store.get(s1.id).teacher_id == admin.id and store.get(s2.id).teacher_id == admin.id
    t2 = store.create("ucitel2", "heslo-1234", role="teacher", email="u2@x.cz")
    store.update(s1.id, teacher_id=t2.id)
    store.update(t2.id, role="student")                                     # no longer a teacher
    assert store.get(s1.id).teacher_id == admin.id


def test_csv_import_teacher_column(store):
    store.create("boss", "heslo-1234", role="admin", email="boss@x.cz")
    t = store.create("ucitel", "heslo-1234", role="teacher", email="u@x.cz")
    rows = store.import_csv("username;email;teacher;role\nanna;a@x.cz;ucitel;\nbob;b@x.cz;nikdo;\n"
                            "cyril;c@x.cz;;admin\n")
    by = {r["username"]: r for r in rows}
    assert by["anna"]["status"] == "created" and store.by_name("anna").teacher_id == t.id
    assert by["bob"]["error"] == "accounts.err.bad_teacher"
    assert store.by_name("cyril").role == "admin"
    # a teacher imports only students of their own, role and teacher columns are ignored
    rows = store.import_csv("username;email;teacher;role\ndana;d@x.cz;boss;admin\n", "student", t.id,
                            only_students=True)
    assert rows[0]["status"] == "created"
    dana = store.by_name("dana")
    assert dana.role == "student" and dana.teacher_id == t.id


def test_old_app_db_gets_teacher_column(tmp_path):
    path = tmp_path / "app.db"
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            full_name TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '',
            role TEXT NOT NULL DEFAULT 'student', pw_hash TEXT NOT NULL, must_change INTEGER NOT NULL DEFAULT 1,
            active INTEGER NOT NULL DEFAULT 1, token TEXT NOT NULL, created TEXT NOT NULL, last_login TEXT);
        INSERT INTO users (username, pw_hash, token, created) VALUES ('old', 'x', 't', '2026-01-01');
    """)
    conn.commit()
    conn.close()
    s = AccountStore(path)
    assert s.by_name("old").teacher_id is None and s.by_name("old").email == ""


# ---------------------------------------------------------------- switching more users on / off
class _Config(Config):
    def __init__(self, base: Path, mode: str = "local"):
        super().__init__()
        self.data["mode"] = mode
        self._base = base

    @property
    def data_dir(self) -> Path:
        return self._base


@pytest.fixture()
def state(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    engine = SQLiteEngine(data / "cinema.db", data / "sandboxes")
    st = AppState(_Config(data), engine, None, NoAuth(), site=SiteSettings(data / "site.json"))
    st.apply_users()
    return st


def test_switch_on_moves_the_one_users_data(state):
    data = state.config.data_dir
    assert not state.multi_user and not state.auth.requires_login and not state.engine.restricted
    (data / "progress.json").write_text(json.dumps({"version": 1, "exercises": {"ex1": {"solved": True}}}),
                                        encoding="utf-8")
    mine = state.engine.create_sandbox("local")
    state.engine.run("CREATE TABLE mine_only (a int)", mine)
    copy = state.engine.example_copy("local", "t.ex")

    acc = users_mode.enable_first(state, "boss", "boss@x.cz", "heslo-1234", "Šéf")
    assert state.multi_user and state.auth.requires_login and state.engine.restricted
    assert acc.role == "admin" and not acc.must_change
    assert state.accounts.progress(acc.id) == {"ex1": {"solved": True}}
    moved = state.engine.create_sandbox(f"u{acc.id}")
    assert any(t.name == "mine_only" for t in state.engine.tables(moved))
    assert not Path(mine.location).exists() and not Path(copy.location).exists()
    assert state.engine.example_copy(f"u{acc.id}", "t.ex", create=False) is not None
    assert err(users_mode.enable_first, state, "x2", "x2@x.cz", "heslo-1234") == "users_mode.err.accounts_exist"


def test_switch_off_and_on_again(state):
    acc = users_mode.enable_first(state, "boss", "boss@x.cz", "heslo-1234")
    student = state.accounts.create("s1", "heslo-1234", email="s1@x.cz")
    users_mode.disable(state, acc)
    assert not state.multi_user and not state.auth.requires_login
    user = state.auth.current_user({})
    assert user.account_id == acc.id and user.id == f"u{acc.id}" and user.is_admin   # the admin's data
    # on again: accounts exist, only an administrator may switch on
    assert err(users_mode.enable_existing, state, "s1", "heslo-1234") == "users_mode.err.not_admin"
    assert err(users_mode.enable_existing, state, "boss", "spatne") == "accounts.err.bad_login"
    users_mode.enable_existing(state, "boss@x.cz", "heslo-1234")
    assert state.multi_user and state.accounts.get(student.id) is not None


def test_forced_by_configuration(tmp_path):
    data = tmp_path / "d"
    data.mkdir()
    st = AppState(_Config(data, "web"), SQLiteEngine(data / "c.db", data / "sb"), None, NoAuth(),
                  site=SiteSettings(data / "site.json"))
    st.apply_users()
    assert st.multi_user and st.auth.requires_login
    acc = st.accounts.create("boss", "heslo-1234", role="admin", email="b@x.cz")
    assert err(users_mode.disable, st, acc) == "users_mode.err.forced"


def test_not_isolated_engine_refuses(state):
    state.engine.isolated = False                   # e.g. external PostgreSQL without CREATEROLE
    state.engine.isolation_problem = "no CREATEROLE"
    assert err(users_mode.enable_first, state, "boss", "b@x.cz", "heslo-1234") == "users_mode.err.not_isolated"


# ---------------------------------------------------------------- start: secret, listening address
def test_storage_secret_generated_once(tmp_path, monkeypatch):
    from app import main
    cfg = _Config(tmp_path)
    first = main.storage_secret(cfg)
    assert len(first) >= 32 and main.storage_secret(cfg) == first
    cfg.server["storage_secret"] = "change-me-to-a-long-random-string"
    with pytest.raises(SystemExit):
        main.storage_secret(cfg)


def test_listen_only_locally_without_login(state, monkeypatch):
    from app import main
    monkeypatch.delenv("SQLTRAINER_DOCKER", raising=False)
    state.config.server["host"] = "0.0.0.0"
    assert main.listen_host(state.config, state) == "127.0.0.1"
    users_mode.enable_first(state, "boss", "boss@x.cz", "heslo-1234")
    assert main.listen_host(state.config, state) == "0.0.0.0"
    users_mode.disable(state, state.accounts.by_name("boss"))
    monkeypatch.setenv("SQLTRAINER_DOCKER", "1")                     # Docker: the port mapping decides
    assert main.listen_host(state.config, state) == "0.0.0.0"
