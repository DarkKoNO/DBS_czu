"""User accounts for web mode: data/app.db (SQLite, stdlib only).

Tables:
  users     – login name, full name, e-mail, role (student | teacher | admin), scrypt password hash,
              must_change (forced password change on the next login), active, session token, timestamps
  progress  – exercise progress per account (JSON, the same shape as data/progress.json)

The session token is stored in the browser storage at login; changing or resetting the password,
deactivating or deleting the account changes / removes it, which logs out every open browser.
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import re
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROLES = ("student", "teacher", "admin")
MIN_PASSWORD = 8
USERNAME_RE = re.compile(r"^[A-Za-z0-9._@-]{2,64}$")

# login throttling: after MAX_FAILURES failed attempts within WINDOW_S the login name is locked for LOCK_S
# seconds; the client address has a higher limit (a school network / proxy shares one address)
MAX_FAILURES = 5
MAX_FAILURES_CLIENT = 30
WINDOW_S = 15 * 60
LOCK_S = 5 * 60

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id           INTEGER PRIMARY KEY,
    username     TEXT NOT NULL UNIQUE COLLATE NOCASE,
    full_name    TEXT NOT NULL DEFAULT '',
    email        TEXT NOT NULL DEFAULT '',
    role         TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'teacher', 'admin')),
    pw_hash      TEXT NOT NULL,
    must_change  INTEGER NOT NULL DEFAULT 1,
    active       INTEGER NOT NULL DEFAULT 1,
    token        TEXT NOT NULL,
    created      TEXT NOT NULL,
    last_login   TEXT
);
CREATE TABLE IF NOT EXISTS progress (
    user_id  INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    data     TEXT NOT NULL DEFAULT '{}',
    updated  TEXT
);
"""


class AccountError(Exception):
    """A user-facing error; `key` is an i18n key (accounts.err.*), `params` its values."""

    def __init__(self, key: str, **params: Any):
        super().__init__(key)
        self.key = key
        self.params = params


@dataclass
class Account:
    id: int
    username: str
    full_name: str
    email: str
    role: str
    must_change: bool
    active: bool
    token: str
    created: str
    last_login: str | None
    solved: int = 0                 # number of solved exercises (filled by list_accounts)

    @property
    def display(self) -> str:
        return self.full_name or self.username


# ------------------------------------------------------------------ passwords
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    n, r, p = 2 ** 14, 8, 1
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt, digest = stored.split("$")
        if algo != "scrypt":
            return False
        got = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt), n=int(n), r=int(r),
                             p=int(p), dklen=len(digest) // 2)
        return hmac.compare_digest(got.hex(), digest)
    except (ValueError, TypeError):
        return False


def generate_password(length: int = 10) -> str:
    """Readable random password (no 0/O, 1/l/I)."""
    alphabet = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def check_password_rules(password: str, username: str = "") -> None:
    if len(password) < MIN_PASSWORD:
        raise AccountError("accounts.err.short", n=MIN_PASSWORD)
    if username and password.lower() == username.lower():
        raise AccountError("accounts.err.same_as_name")


def _now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------------ throttling
class Throttle:
    """In-memory counter of failed logins per key (login name, client address)."""

    def __init__(self) -> None:
        self._fails: dict[str, list[float]] = {}
        self._locked: dict[str, float] = {}
        self._lock = threading.Lock()

    def locked_for(self, *keys: str) -> int:
        """Seconds until the lock ends (0 = not locked)."""
        now = time.monotonic()
        with self._lock:
            left = max((self._locked.get(k, 0) - now for k in keys if k), default=0)
        return int(left + 0.999) if left > 0 else 0

    def failed(self, key: str, limit: int = MAX_FAILURES) -> None:
        if not key:
            return
        now = time.monotonic()
        with self._lock:
            for k in (key,):
                recent = [t for t in self._fails.get(k, []) if now - t < WINDOW_S] + [now]
                self._fails[k] = recent
                if len(recent) >= limit:
                    self._locked[k] = now + LOCK_S
                    self._fails[k] = []

    def succeeded(self, *keys: str) -> None:
        with self._lock:
            for k in keys:
                self._fails.pop(k, None)
                self._locked.pop(k, None)


# ------------------------------------------------------------------ store
class AccountStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.throttle = Throttle()
        self._lock = threading.Lock()
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @staticmethod
    def _account(row: sqlite3.Row) -> Account:
        keys = row.keys()
        return Account(id=row["id"], username=row["username"], full_name=row["full_name"], email=row["email"],
                       role=row["role"], must_change=bool(row["must_change"]), active=bool(row["active"]),
                       token=row["token"], created=row["created"], last_login=row["last_login"],
                       solved=row["solved"] if "solved" in keys else 0)

    # -------------------------------------------------------------- queries
    def count(self) -> int:
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def get(self, user_id: int) -> Account | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._account(row) if row else None

    def by_name(self, username: str) -> Account | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
        return self._account(row) if row else None

    def list_accounts(self) -> list[Account]:
        with self._connect() as conn:
            rows = conn.execute("SELECT u.*, p.data AS pdata FROM users u LEFT JOIN progress p ON p.user_id = u.id "
                                "ORDER BY u.role DESC, u.username").fetchall()
        result = []
        for row in rows:
            acc = self._account(row)
            try:
                acc.solved = sum(1 for v in json.loads(row["pdata"] or "{}").values() if v.get("solved"))
            except (ValueError, AttributeError):
                acc.solved = 0
            result.append(acc)
        return result

    # -------------------------------------------------------------- changes
    def create(self, username: str, password: str, *, role: str = "student", full_name: str = "",
               email: str = "", must_change: bool = True) -> Account:
        username = username.strip()
        if not USERNAME_RE.match(username):
            raise AccountError("accounts.err.bad_name")
        if role not in ROLES:
            raise AccountError("accounts.err.bad_role", role=role)
        check_password_rules(password, username)
        with self._lock, self._connect() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO users (username, full_name, email, role, pw_hash, must_change, token, created) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (username, full_name.strip(), email.strip(), role, hash_password(password), int(must_change),
                     secrets.token_hex(16), _now()))
            except sqlite3.IntegrityError:
                raise AccountError("accounts.err.exists", name=username) from None
            new_id = cur.lastrowid
        return self.get(new_id)

    def update(self, user_id: int, *, full_name: str | None = None, email: str | None = None,
               role: str | None = None, active: bool | None = None) -> Account:
        acc = self._require(user_id)
        if role is not None and role not in ROLES:
            raise AccountError("accounts.err.bad_role", role=role)
        # the last active admin must stay an active admin
        if acc.role == "admin" and acc.active and (role not in (None, "admin") or active is False):
            self._keep_one_admin(user_id)
        fields, values = [], []
        for name, value in (("full_name", full_name), ("email", email), ("role", role)):
            if value is not None:
                fields.append(f"{name} = ?")
                values.append(value.strip() if name != "role" else value)
        if active is not None:
            fields += ["active = ?", "token = ?"] if not active else ["active = ?"]
            values += [0, secrets.token_hex(16)] if not active else [1]
        if fields:
            with self._lock, self._connect() as conn:
                conn.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?", (*values, user_id))
        return self.get(user_id)

    def set_password(self, user_id: int, password: str, *, must_change: bool = False) -> Account:
        """New password and a new session token (other browsers are logged out)."""
        acc = self._require(user_id)
        check_password_rules(password, acc.username)
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE users SET pw_hash = ?, must_change = ?, token = ? WHERE id = ?",
                         (hash_password(password), int(must_change), secrets.token_hex(16), user_id))
        return self.get(user_id)

    def change_own_password(self, user_id: int, old: str, new: str) -> Account:
        with self._connect() as conn:
            row = conn.execute("SELECT pw_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None or not verify_password(old, row["pw_hash"]):
            raise AccountError("accounts.err.wrong_old")
        if old == new:
            raise AccountError("accounts.err.same_password")
        return self.set_password(user_id, new, must_change=False)

    def reset_password(self, user_id: int) -> str:
        """Admin: a generated password the user must change at the next login."""
        password = generate_password()
        self.set_password(user_id, password, must_change=True)
        return password

    def delete(self, user_id: int) -> Account:
        acc = self._require(user_id)
        if acc.role == "admin" and acc.active:
            self._keep_one_admin(user_id)
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        return acc

    def _require(self, user_id: int) -> Account:
        acc = self.get(user_id)
        if acc is None:
            raise AccountError("accounts.err.not_found")
        return acc

    def _keep_one_admin(self, user_id: int) -> None:
        with self._connect() as conn:
            others = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'admin' AND active = 1 AND id <> ?",
                                  (user_id,)).fetchone()[0]
        if not others:
            raise AccountError("accounts.err.last_admin")

    # -------------------------------------------------------------- login
    def authenticate(self, username: str, password: str, client: str = "") -> Account:
        """The account for a correct name + password; AccountError otherwise (also when throttled)."""
        name_key = "u:" + username.strip().lower()
        client_key = "c:" + client if client else ""
        left = self.throttle.locked_for(name_key, client_key)
        if left:
            raise AccountError("accounts.err.locked", s=left)
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
        # verify even an unknown name (against a dummy hash), so the time does not reveal which names exist
        ok = verify_password(password, row["pw_hash"] if row else _DUMMY_HASH)
        if not row or not ok:
            self.throttle.failed(name_key)
            self.throttle.failed(client_key, MAX_FAILURES_CLIENT)
            raise AccountError("accounts.err.bad_login")
        if not row["active"]:
            raise AccountError("accounts.err.inactive")
        self.throttle.succeeded(name_key)
        with self._lock, self._connect() as conn:
            conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (_now(), row["id"]))
        return self.get(row["id"])

    def session_account(self, user_id: Any, token: Any) -> Account | None:
        """The logged-in account for the values kept in the browser storage (None = not logged in)."""
        try:
            acc = self.get(int(user_id))
        except (TypeError, ValueError):
            return None
        if acc is None or not acc.active or not token or not hmac.compare_digest(acc.token, str(token)):
            return None
        return acc

    # -------------------------------------------------------------- progress
    def progress(self, user_id: int) -> dict[str, dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT data FROM progress WHERE user_id = ?", (user_id,)).fetchone()
        try:
            data = json.loads(row["data"]) if row else {}
        except ValueError:
            data = {}
        return data if isinstance(data, dict) else {}

    def save_progress(self, user_id: int, data: dict[str, dict[str, Any]]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("INSERT INTO progress (user_id, data, updated) VALUES (?, ?, ?) "
                         "ON CONFLICT(user_id) DO UPDATE SET data = excluded.data, updated = excluded.updated",
                         (user_id, json.dumps(data, ensure_ascii=False), _now()))

    # -------------------------------------------------------------- first admin, CSV import
    def ensure_admin(self, username: str = "", password: str = "") -> tuple[str, str] | None:
        """No account yet: create the first admin (from the arguments, else 'admin' with a generated
        password that must be changed). Returns (name, password) when the password was generated."""
        if self.count():
            return None
        if username and password:
            self.create(username, password, role="admin", must_change=False)
            return None
        password = generate_password(12)
        self.create(username or "admin", password, role="admin", must_change=True)
        return username or "admin", password

    def import_csv(self, text: str, default_role: str = "student") -> list[dict[str, str]]:
        """Create accounts from CSV text. Columns (header, any order, ; or , separated):
        username (required), full_name / name, email, role, password. A missing password is generated.

        Returns one row per input line: username, full_name, role, password (only new accounts, generated or
        given), status ("created" | "exists" | "error"), error (i18n key)."""
        text = text.lstrip("﻿").strip()
        if not text:
            return []
        try:
            dialect = csv.Sniffer().sniff(text.splitlines()[0], delimiters=";,\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(io.StringIO(text), dialect=dialect)
        fields = {(f or "").strip().lower(): f for f in reader.fieldnames or []}
        if not any(k in fields for k in ("username", "login", "user")):
            # no header: the first column is the login name, the second the full name
            reader = csv.reader(io.StringIO(text), dialect=dialect)
            rows = [{"username": r[0] if r else "", "full_name": r[1] if len(r) > 1 else "",
                     "email": r[2] if len(r) > 2 else ""} for r in reader]
        else:
            def pick(row: dict, *names: str) -> str:
                for n in names:
                    if n in fields and row.get(fields[n]):
                        return str(row[fields[n]]).strip()
                return ""
            rows = [{"username": pick(r, "username", "login", "user"),
                     "full_name": pick(r, "full_name", "name", "jmeno", "jméno"),
                     "email": pick(r, "email", "e-mail", "mail"),
                     "role": pick(r, "role").lower(),
                     "password": pick(r, "password", "heslo")} for r in reader]
        result = []
        for r in rows:
            name = r.get("username", "").strip()
            if not name:
                continue
            role = r.get("role") or default_role
            password = r.get("password") or generate_password()
            out = {"username": name, "full_name": r.get("full_name", ""), "role": role, "password": "",
                   "status": "created", "error": ""}
            try:
                self.create(name, password, role=role, full_name=r.get("full_name", ""), email=r.get("email", ""),
                            must_change=True)
                out["password"] = password
            except AccountError as e:
                out["status"] = "exists" if e.key == "accounts.err.exists" else "error"
                out["error"] = e.key
            result.append(out)
        return result


def passwords_csv(rows: list[dict[str, str]]) -> str:
    """The new accounts with their passwords (for handing out), ';' separated, UTF-8 with BOM for Excel."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["username", "full_name", "role", "password"])
    for r in rows:
        if r.get("password"):
            w.writerow([r["username"], r.get("full_name", ""), r.get("role", ""), r["password"]])
    return "﻿" + buf.getvalue()


_DUMMY_HASH = hash_password(secrets.token_hex(8))
