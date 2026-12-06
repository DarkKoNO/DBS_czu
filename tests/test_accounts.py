"""Web mode accounts: passwords, roles, sessions, throttling, progress, CSV import."""
from __future__ import annotations

import pytest

from app import accounts as acc_mod
from app.accounts import AccountError, AccountStore, hash_password, verify_password
from app.auth import PasswordAuth, make_auth
from app.progress import AccountProgress, Progress


@pytest.fixture()
def store(tmp_path):
    return AccountStore(tmp_path / "app.db")


def err(fn, *a, **kw) -> str:
    with pytest.raises(AccountError) as e:
        fn(*a, **kw)
    return e.value.key


def test_password_hash():
    h = hash_password("tajne-heslo")
    assert h.startswith("scrypt$") and "tajne" not in h
    assert verify_password("tajne-heslo", h)
    assert not verify_password("jine-heslo", h)
    assert not verify_password("x", "garbage")
    assert hash_password("a") != hash_password("a")          # salted


def test_first_admin(store):
    created = store.ensure_admin()
    assert created and created[0] == "admin" and len(created[1]) >= 8
    a = store.by_name("admin")
    assert a.role == "admin" and a.must_change
    assert store.ensure_admin() is None                      # only when there is no account


def test_first_admin_from_env(tmp_path):
    s = AccountStore(tmp_path / "x.db")
    assert s.ensure_admin("boss", "Velmi-tajne1") is None
    assert s.authenticate("boss", "Velmi-tajne1").role == "admin"
    assert not s.by_name("boss").must_change


def test_create_and_rules(store):
    store.create("jnovak", "heslo-1234", full_name="Jan Novák", email="jnovak@test.cz")
    assert err(store.create, "JNOVAK", "heslo-1234") == "accounts.err.exists"     # names ignore case
    assert err(store.create, "x", "heslo-1234") == "accounts.err.bad_name"
    assert err(store.create, "bad name", "heslo-1234") == "accounts.err.bad_name"
    assert err(store.create, "kratke", "abc") == "accounts.err.short"
    assert err(store.create, "samename", "samename") == "accounts.err.same_as_name"
    assert err(store.create, "r", "heslo-1234", role="god") in ("accounts.err.bad_name", "accounts.err.bad_role")
    assert err(store.create, "rr", "heslo-1234", role="god") == "accounts.err.bad_role"


def test_login_and_session(store):
    a = store.create("eva", "heslo-1234", role="teacher", must_change=False, email="eva@test.cz")
    got = store.authenticate("Eva", "heslo-1234")
    assert got.id == a.id and got.last_login
    assert err(store.authenticate, "eva", "spatne") == "accounts.err.bad_login"
    assert err(store.authenticate, "nikdo", "heslo-1234") == "accounts.err.bad_login"

    storage: dict = {}
    auth = make_auth(True, store)
    assert auth.requires_login and auth.current_user(storage) is None
    PasswordAuth.login(storage, got)
    user = auth.current_user(storage)
    assert user.id == f"u{a.id}" and user.is_teacher and not user.is_admin
    # a new password logs out the other browsers (the token changes)
    store.set_password(a.id, "nove-heslo-1")
    assert auth.current_user(storage) is None
    PasswordAuth.login(storage, store.authenticate("eva", "nove-heslo-1"))
    store.update(a.id, active=False)                         # blocked: logged out, cannot log in
    assert auth.current_user(storage) is None
    assert err(store.authenticate, "eva", "nove-heslo-1") == "accounts.err.inactive"
    assert make_auth(False, None).current_user({}).is_admin


def test_change_own_password(store):
    a = store.create("petr", "heslo-1234", email="petr@test.cz")
    assert a.must_change
    assert err(store.change_own_password, a.id, "spatne", "nove-heslo-1") == "accounts.err.wrong_old"
    assert err(store.change_own_password, a.id, "heslo-1234", "heslo-1234") == "accounts.err.same_password"
    assert not store.change_own_password(a.id, "heslo-1234", "nove-heslo-1").must_change
    pw = store.reset_password(a.id)
    assert store.authenticate("petr", pw).must_change


def test_throttling(store, monkeypatch):
    store.create("ota", "heslo-1234", email="ota@test.cz")
    for _ in range(acc_mod.MAX_FAILURES):
        err(store.authenticate, "ota", "spatne", "1.2.3.4")
    # locked even with the right password, another name from the same address is not
    assert err(store.authenticate, "ota", "heslo-1234", "1.2.3.4") == "accounts.err.locked"
    store.create("iva", "heslo-1234", email="iva@test.cz")
    assert store.authenticate("iva", "heslo-1234", "1.2.3.4")
    t = store.throttle
    t._locked = {k: 0 for k in t._locked}                    # the lock expired
    assert store.authenticate("ota", "heslo-1234", "1.2.3.4")


def test_last_admin_stays(store):
    a = store.create("root", "heslo-1234", role="admin", email="root@test.cz")
    assert err(store.update, a.id, role="student") == "accounts.err.last_admin"
    assert err(store.update, a.id, active=False) == "accounts.err.last_admin"
    assert err(store.delete, a.id) == "accounts.err.last_admin"
    b = store.create("root2", "heslo-1234", role="admin", email="root2@test.cz")
    store.update(a.id, role="teacher")
    assert store.get(a.id).role == "teacher"
    assert err(store.delete, b.id) == "accounts.err.last_admin"


def test_progress_per_account(store):
    a = store.create("s1", "heslo-1234", email="s1@test.cz")
    b = store.create("s2", "heslo-1234", email="s2@test.cz")
    pa = Progress(AccountProgress(store, a.id))
    pa.record("ex1", "SELECT 1", True)
    pa.record("ex2", "SELECT 2", False)
    assert Progress(AccountProgress(store, a.id)).solved_ids() == {"ex1"}
    assert Progress(AccountProgress(store, b.id)).solved_ids() == set()
    assert {x.username: x.solved for x in store.list_accounts()} == {"s1": 1, "s2": 0}
    store.delete(a.id)
    assert store.progress(a.id) == {}


def test_csv_import(store):
    store.create("exists", "heslo-1234", email="exists@test.cz")
    text = ("﻿username;full_name;email;role\nanna;Anna Malá;anna@x.cz;\nbob;Bob;bob@x.cz;teacher\n"
            "exists;X;e@x.cz;\n;;;\nb a d;;;\nnomail;N;;\n")
    rows = store.import_csv(text)
    by = {r["username"]: r for r in rows}
    assert by["anna"]["status"] == "created" and by["anna"]["role"] == "student" and len(by["anna"]["password"]) == 10
    assert by["bob"]["role"] == "teacher"
    assert by["exists"]["status"] == "exists" and not by["exists"]["password"]
    assert by["b a d"]["status"] == "error"
    assert by["nomail"]["status"] == "error" and by["nomail"]["error"] == "accounts.err.email_required"
    assert store.authenticate("anna", by["anna"]["password"]).must_change
    assert store.by_name("anna").full_name == "Anna Malá"
    # without a header, comma separated
    rows = store.import_csv("cyril,Cyril Nový,c@x.cz\ndana,Dana,d@x.cz")
    assert [r["status"] for r in rows] == ["created", "created"]
    assert store.by_name("cyril").email == "c@x.cz"
    csv_text = acc_mod.passwords_csv(rows)
    assert csv_text.startswith("﻿username;") and "cyril;" in csv_text


def test_safe_next():
    from app.ui.account_pages import safe_next
    assert safe_next("/topic/x?y=1") == "/topic/x?y=1"
    assert safe_next("//evil.com") == "/"
    assert safe_next("https://evil.com") == "/"
    assert safe_next(None) == "/"


def test_drop_sandbox(engine):
    sb = engine.create_sandbox("u999")
    engine.create_sandbox("u999__tx")
    engine.drop_sandbox("u999")
    assert not any(p.name.startswith("u999") for p in engine.sandbox_dir.glob("*.db"))
    assert sb.location
