"""PostgreSQL implementation of the Engine interface (bundled or external server).

Layout inside the database:
- <pg_schema>                 pristine sample data (examples run here, always rolled back),
- <pg_schema>_sb_<user_id>    one schema per user sandbox (+ <…>__<copy> example copies),
- <pg_schema>_meta            the engine's own bookkeeping (times of use of the copies).
The engine never creates, changes or drops anything outside these schemas.

Isolation (when the application's database user may create roles: superuser or CREATEROLE):
the SQL of a user never runs with the rights of the application. Each user has a login role
<pg_schema>_u_<user_id> without any privilege that owns only their own schemas; the pristine schema
belongs to the role <pg_schema>_teach (runs there are always rolled back). Everything that touches objects
a user could have made (their SQL, filling and resetting their schemas, counting rows) runs on a
connection *logged in* as that role - not SET ROLE, which code of the user could undo with RESET ROLE.
The application connection only creates, renames and drops schemas and keeps the bookkeeping.
The role passwords are derived from the application's password (nothing more to store).
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import threading
import time
from contextlib import contextmanager, suppress
from typing import Any, Callable, Iterator

from . import datasets
from .engine import (SAMPLE_TABLES, ColumnInfo, CopyStats, ForeignKey, OpenLocations, ResetKind, data_statements, missing_dataset_tables,
                     Sandbox, SQLError, StatementResult, TableInfo, TclEmulator, is_tcl, split_sql)

try:
    import psycopg
    from psycopg import sql as pgsql
except ImportError:                     # pragma: no cover - psycopg is in requirements.txt
    psycopg = None


def _ident(name: str) -> str:
    if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", name):
        raise ValueError(f"invalid schema name: {name!r}")
    return name


class _Watchdog:
    """Cancels the running statement from the client side when it runs too long.

    statement_timeout alone is not enough: the user's SQL can switch it off (SET statement_timeout = 0).
    `waiting` (live sessions A / B): a statement that waits for a lock of the other session is not
    working, it may wait up to `max_wait_s` (as in a real PostgreSQL client) - checked when the time is up."""

    RECHECK_S = 1.0

    def __init__(self, conn: Any, seconds: float, waiting: Callable[[], bool] | None = None,
                 max_wait_s: float = 0) -> None:
        self.conn = conn
        self.waiting = waiting
        self.deadline = 0.0
        self.max_wait_s = max_wait_s
        self.timer = self._timer(seconds)
        self.lock = threading.Lock()
        self.done = False

    def _timer(self, seconds: float) -> threading.Timer:
        t = threading.Timer(seconds, self._fire)
        t.daemon = True
        return t

    def _fire(self) -> None:
        if self.waiting is not None and time.monotonic() < self.deadline:
            with suppress(Exception):
                if self.waiting():
                    with self.lock:
                        if not self.done:
                            self.timer = self._timer(self.RECHECK_S)
                            self.timer.start()
                    return
        with suppress(Exception):
            self.conn.cancel_safe(timeout=3)

    def __enter__(self) -> "_Watchdog":
        self.deadline = time.monotonic() + self.max_wait_s
        self.timer.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        with self.lock:
            self.done = True
            self.timer.cancel()


class PostgresEngine:
    name = "postgres"
    WATCHDOG_EXTRA_S = 2          # the client cancels a statement this long after statement_timeout

    def __init__(self, *, host: str, port: int, database: str, user: str, password: str,
                 schema: str = "sql_trainer", timeout_s: float = 5, max_rows: int = 500, label: str = "",
                 isolate: bool = True):
        if psycopg is None:
            raise RuntimeError("psycopg is not installed")
        self.params = dict(host=host, port=port, dbname=database, user=user, password=password)
        self.label = label          # e.g. "PostgreSQL 19.0.0 (bundled, port 54329)" for describe()
        self.schema = _ident(schema.lower())
        self.timeout_s = timeout_s
        self.max_rows = max_rows
        self.open_locations = OpenLocations()
        self._meta_ready = False
        self.isolate = isolate                  # False: run everything as the application (old behaviour)
        self._isolated: bool | None = None      # found out on first use (see `isolated`)
        self.isolation_problem = ""             # why the users are not isolated (Settings, multi-user check)
        self._superuser = False
        self._roles_ready: set[str] = set()
        self._owner_checked: set[str] = set()
        self._role_lock = threading.Lock()

    # ------------------------------------------------------------------ connections
    @contextmanager
    def _conn(self, role: str | None = None, *, autocommit: bool = False) -> Iterator[Any]:
        """A connection of the application, or (role given) one logged in as that user role."""
        params = self.params if role is None else {**self.params, "user": role,
                                                   "password": self._role_password(role)}
        conn = psycopg.connect(**params, connect_timeout=5, autocommit=autocommit)
        try:
            yield conn
        finally:
            conn.close()

    # ------------------------------------------------------------------ user roles (isolation)
    def _role_password(self, role: str) -> str:
        key = (self.params.get("password") or "sql-trainer").encode("utf-8")
        return hmac.new(key, role.encode("utf-8"), hashlib.sha256).hexdigest()[:40]

    @staticmethod
    def _uid(user_id: str, room: int) -> str:
        return re.sub(r"[^a-z0-9_]", "", user_id.lower())[:room] or "anonymous"

    def user_role(self, user_id: str) -> str:
        return _ident(f"{self.schema}_u_{self._uid(user_id, 63 - len(self.schema) - 3)}")

    @property
    def teach_role(self) -> str:
        return _ident(f"{self.schema}_teach")

    @property
    def isolated(self) -> bool:
        """True when the users' SQL runs under their own roles (the application may create roles and the
        server lets those roles log in). Checked once, on first use."""
        if self._isolated is None:
            with self._role_lock:
                if self._isolated is None:
                    self._isolated = self._probe_isolation()
        return self._isolated

    def _probe_isolation(self) -> bool:
        if not self.isolate:
            self.isolation_problem = "disabled"
            return False
        try:
            with self._conn() as conn:
                row = conn.execute("SELECT rolsuper, rolcreaterole FROM pg_roles WHERE rolname = current_user").fetchone()
        except psycopg.Error as e:
            self.isolation_problem = self._message(e)
            return False
        if not row or not (row[0] or row[1]):
            self.isolation_problem = "the database user may not create roles (CREATEROLE)"
            return False
        self._superuser = bool(row[0])
        try:                    # the server must let the roles log in (pg_hba.conf of an external server)
            self._create_role(self.teach_role)
            with self._conn(self.teach_role) as conn:
                conn.execute("SELECT 1")
        except psycopg.Error as e:
            self.isolation_problem = self._message(e)
            return False
        self.isolation_problem = ""
        return True

    def _create_role(self, role: str) -> None:
        """Create the login role (or reset its password and attributes) - application connection."""
        ident = pgsql.Identifier(role)
        attrs = pgsql.SQL("LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT "
                          "CONNECTION LIMIT 20 PASSWORD {}").format(pgsql.Literal(self._role_password(role)))
        with self._conn() as conn:
            exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)).fetchone()
            try:
                conn.execute(pgsql.SQL("ALTER ROLE {} WITH " if exists else "CREATE ROLE {} WITH ").format(ident) + attrs)
            except psycopg.errors.DuplicateObject:          # made at the same moment by another process
                conn.rollback()
                conn.execute(pgsql.SQL("ALTER ROLE {} WITH ").format(ident) + attrs)
            if not self._superuser:
                # CREATEROLE: become a member, so the application may create schemas for the role and drop them
                grant = ("GRANT {} TO CURRENT_USER WITH INHERIT TRUE, SET TRUE" if conn.info.server_version >= 160000
                         else "GRANT {} TO CURRENT_USER")
                conn.execute(pgsql.SQL(grant).format(ident))
            conn.commit()
        self._roles_ready.add(role)

    def _role_for(self, session: Sandbox) -> str | None:
        """The role that owns the session's schema (made on first use); None = no isolation."""
        if not self.isolated:
            return None
        role = self.teach_role if session.pristine else self.user_role(session.user_id)
        if role not in self._roles_ready:
            with self._role_lock:
                if role not in self._roles_ready:
                    self._create_role(role)
        return role

    def _run_role(self, session: Sandbox) -> str | None:
        """The role for running in the session's schema; hands over a schema still owned by the application
        (made before isolation existed, or moved from an older PostgreSQL version)."""
        role = self._role_for(session)
        if role is not None and session.location not in self._owner_checked:
            with self._conn() as conn:
                row = conn.execute("SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = %s",
                                   (session.location,)).fetchone()
                if row is not None and row[0] != role:
                    self._hand_over(conn, _ident(session.location), role)
                conn.commit()
            self._owner_checked.add(session.location)
        return role

    @staticmethod
    def _hand_over(conn: Any, schema: str, role: str) -> None:
        """Make `role` the owner of the schema and of everything in it (application connection)."""
        r = pgsql.Identifier(role)
        conn.execute(pgsql.SQL("ALTER SCHEMA {} OWNER TO {}").format(pgsql.Identifier(schema), r))
        objects = conn.execute("""
            SELECT CASE c.relkind WHEN 'v' THEN 'VIEW' WHEN 'm' THEN 'MATERIALIZED VIEW' WHEN 'S' THEN 'SEQUENCE'
                                  WHEN 'f' THEN 'FOREIGN TABLE' WHEN 'c' THEN 'TYPE' ELSE 'TABLE' END,
                   quote_ident(n.nspname) || '.' || quote_ident(c.relname)
            FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = %(s)s AND c.relkind IN ('r', 'p', 'v', 'm', 'f', 'c', 'S')
              AND NOT (c.relkind = 'S' AND EXISTS (SELECT 1 FROM pg_depend d WHERE d.classid = 'pg_class'::regclass
                       AND d.objid = c.oid AND d.deptype IN ('a', 'i')))
            UNION ALL
            SELECT 'ROUTINE', p.oid::regprocedure::text FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = %(s)s
            UNION ALL
            SELECT CASE t.typtype WHEN 'd' THEN 'DOMAIN' ELSE 'TYPE' END,
                   quote_ident(n.nspname) || '.' || quote_ident(t.typname)
            FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace
            WHERE n.nspname = %(s)s AND t.typtype IN ('d', 'e', 'r')
            UNION ALL
            SELECT 'COLLATION', quote_ident(n.nspname) || '.' || quote_ident(c.collname)
            FROM pg_collation c JOIN pg_namespace n ON n.oid = c.collnamespace WHERE n.nspname = %(s)s
            """, {"s": schema}).fetchall()
        for kind, name in objects:
            conn.execute("SAVEPOINT own")
            try:
                safe = name.replace("{", "{{").replace("}", "}}")        # quoted by the server (quote_ident)
                conn.execute(pgsql.SQL(f"ALTER {kind} {safe} OWNER TO {{}}").format(r))
                conn.execute("RELEASE SAVEPOINT own")
            except psycopg.Error:
                conn.execute("ROLLBACK TO SAVEPOINT own")

    def _drop_role(self, conn: Any, role: str) -> None:
        """Drop a user's role (account deleted); its schemas are already gone."""
        if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)).fetchone():
            return
        conn.execute("SAVEPOINT role")
        try:
            conn.execute(pgsql.SQL("DROP OWNED BY {}").format(pgsql.Identifier(role)))
            conn.execute(pgsql.SQL("DROP ROLE {}").format(pgsql.Identifier(role)))
            conn.execute("RELEASE SAVEPOINT role")
        except psycopg.Error:           # e.g. still connected: the role stays, it owns nothing important
            conn.execute("ROLLBACK TO SAVEPOINT role")
        self._roles_ready.discard(role)

    def _replace_schema(self, schema: str, role: str | None, fill: Callable[[Any, str], None], *, drop: bool,
                        before_commit: Callable[[Any], None] | None = None) -> None:
        """Build `schema` anew. With a role: an empty schema owned by the role is filled on a connection of
        that role under a temporary name and then renamed in place (one step for the others).
        drop: replace an existing schema; otherwise DuplicateSchema when it exists already."""
        ident = pgsql.Identifier(_ident(schema))
        if role is None:
            with self._conn() as conn:
                conn.execute("SET LOCAL lock_timeout = 5000")
                if drop:
                    conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(ident))
                conn.execute(pgsql.SQL("CREATE SCHEMA {}").format(ident))
                fill(conn, schema)
                if before_commit is not None:
                    before_commit(conn)
                conn.commit()
            return
        tmp = _ident(f"{self.schema}_tmp_{secrets.token_hex(6)}")
        with self._conn() as conn:
            conn.execute(pgsql.SQL("CREATE SCHEMA {} AUTHORIZATION {}").format(pgsql.Identifier(tmp),
                                                                               pgsql.Identifier(role)))
            conn.commit()
        try:
            with self._conn(role) as rc:
                fill(rc, tmp)
                rc.commit()
            with self._conn() as conn:
                conn.execute("SET LOCAL lock_timeout = 5000")
                if drop:
                    conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(ident))
                conn.execute(pgsql.SQL("ALTER SCHEMA {} RENAME TO {}").format(pgsql.Identifier(tmp), ident))
                if before_commit is not None:
                    before_commit(conn)
                conn.commit()
        except BaseException:
            with suppress(psycopg.Error), self._conn() as conn:
                conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(pgsql.Identifier(tmp)))
                conn.commit()
            raise
        self._owner_checked.add(schema)

    def test_connection(self) -> str:
        """Return the server version, raise SQLError on failure."""
        try:
            with self._conn() as conn:
                return conn.execute("SELECT version()").fetchone()[0]
        except psycopg.Error as e:
            raise SQLError(self._message(e)) from None

    def schema_exists(self, schema: str | None = None) -> bool:
        with self._conn() as conn:
            row = conn.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s", (schema or self.schema,)).fetchone()
            return row is not None

    def is_initialized(self) -> bool:
        try:
            with self._conn() as conn:
                row = conn.execute("SELECT count(*) FROM pg_tables WHERE schemaname = %s AND tablename = ANY(%s)",
                                   (self.schema, SAMPLE_TABLES)).fetchone()
                return row[0] == len(SAMPLE_TABLES)
        except psycopg.Error:
            return False

    # ------------------------------------------------------------------ schema scripts
    @staticmethod
    def schema_sql() -> str:
        return datasets.schema_script("postgres")

    @staticmethod
    def data_sql() -> str:
        return datasets.data_script()

    def _create_in_schema(self, conn: Any, schema: str, tables: list[str] | None = None, *,
                          selected: list[str] | None = None, with_data: bool = True) -> None:
        """Create the collation, the tables and data of the selected datasets (None = all) in `schema`
        (inside the current transaction)."""
        schema = _ident(schema)
        conn.execute(pgsql.SQL("SET LOCAL search_path TO {}").format(pgsql.Identifier(schema)))
        if selected is not None and not selected:
            return
        script = datasets.schema_script("postgres", selected)
        try:
            conn.execute("SAVEPOINT coll")
            conn.execute(pgsql.SQL("CREATE COLLATION IF NOT EXISTS {}.cs (provider = icu, locale = 'cs-CZ')")
                         .format(pgsql.Identifier(schema)))
            conn.execute("RELEASE SAVEPOINT coll")
        except psycopg.Error:
            conn.execute("ROLLBACK TO SAVEPOINT coll")
            script = script.replace(" COLLATE cs", "")
        for stmt in split_sql(script):
            if tables is None or any(re.search(rf"CREATE TABLE {t}\b", stmt) for t in tables):
                conn.execute(stmt)
        if with_data:
            for stmt in split_sql(datasets.data_script(selected)):
                conn.execute(stmt)
            self._analyze(conn, schema)

    @staticmethod
    def _analyze(conn: Any, schema: str) -> None:
        """Statistics for the optimizer right away (not when autovacuum gets to it): the plans shown by
        EXPLAIN on the physical pages must not depend on when the copy was made (~50 ms for all tables)."""
        names = [r[0] for r in conn.execute(
            "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = %s AND c.relkind = 'r'", (schema,)).fetchall()]
        for name in names:
            conn.execute(pgsql.SQL("ANALYZE {}").format(pgsql.Identifier(schema, name)))

    def initialize(self) -> None:
        """(Re)create the pristine schema with the sample data. Drops only that schema."""
        role = self._role_for(self.pristine())
        self._replace_schema(self.schema, role, self._create_in_schema, drop=True)
        self._owner_checked.add(self.schema)

    # ------------------------------------------------------------------ sandboxes
    def pristine(self) -> Sandbox:
        return Sandbox("pristine", self.schema, pristine=True)

    def sandbox_schema(self, user_id: str) -> str:
        return _ident(f"{self.schema}_sb_{self._uid(user_id, 63 - len(self.schema) - 4)}")

    def create_sandbox(self, user_id: str) -> Sandbox:
        sandbox = Sandbox(user_id, self.sandbox_schema(user_id))
        with self._conn() as conn:
            exists = self._schema_present(conn, sandbox.location)
        if not exists:
            try:
                self._replace_schema(sandbox.location, self._role_for(sandbox), self._create_in_schema, drop=False)
            except psycopg.errors.DuplicateSchema:      # made at the same moment by another tab
                pass
        return sandbox

    def drop_sandbox(self, user_id: str) -> None:
        """Drop the user's schema, all their example copies and their role (account deleted)."""
        schema = self.sandbox_schema(user_id)
        with self._conn() as conn:
            names = [r[0] for r in conn.execute("SELECT nspname FROM pg_namespace WHERE nspname LIKE %s",
                                                (schema + "%",))]
            for name in names:
                if (name == schema or name.startswith(schema + "__")) and name.startswith(self.schema + "_sb_"):
                    conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(pgsql.Identifier(name)))
                    self._owner_checked.discard(name)
            if self._meta_exists(conn):
                conn.execute(pgsql.SQL("DELETE FROM {} WHERE user_id = %s").format(self._usage), (user_id,))
            if self.isolated:
                self._drop_role(conn, self.user_role(user_id))
            conn.commit()

    def rename_user(self, old: str, new: str) -> None:
        """Give the data of user `old` (my database, example copies) to `new`, who has none yet
        (one user -> the first administrator when more users are switched on)."""
        src, dst = self.sandbox_schema(old), self.sandbox_schema(new)
        new_role = self._role_for(Sandbox(new, dst))
        with self._conn() as conn:
            conn.execute("SET LOCAL lock_timeout = 5000")
            if self._schema_present(conn, src) and not self._schema_present(conn, dst):
                conn.execute(pgsql.SQL("ALTER SCHEMA {} RENAME TO {}").format(pgsql.Identifier(src),
                                                                              pgsql.Identifier(dst)))
                if new_role is not None:
                    self._hand_over(conn, dst, new_role)
            if self._meta_exists(conn):
                copies = conn.execute(pgsql.SQL("SELECT schema_name, copy_key FROM {} WHERE user_id = %s")
                                      .format(self._usage), (old,)).fetchall()
                for schema, key in copies:
                    target = self.copy_schema(new, key)
                    if not self._schema_present(conn, schema) or self._schema_present(conn, target):
                        continue
                    conn.execute(pgsql.SQL("ALTER SCHEMA {} RENAME TO {}").format(pgsql.Identifier(schema),
                                                                                  pgsql.Identifier(target)))
                    if new_role is not None:
                        self._hand_over(conn, target, new_role)
                    conn.execute(pgsql.SQL("UPDATE {} SET schema_name = %s, user_id = %s WHERE schema_name = %s")
                                 .format(self._usage), (target, new, schema))
            old_role = self.user_role(old)
            owns = conn.execute("SELECT count(*) FROM pg_namespace n JOIN pg_roles r ON r.oid = n.nspowner "
                                "WHERE r.rolname = %s", (old_role,)).fetchone()[0]
            if new_role is not None and not owns:
                self._drop_role(conn, old_role)          # owns nothing any more (else it stays with its data)
            conn.commit()
        self._owner_checked = {s for s in self._owner_checked if not s.startswith(src)}

    # ------------------------------------------------------------------ example copies
    # Each copy is a schema <pg_schema>_sb_<user>__<key>_<hash>; the time of its last use is kept in
    # <pg_schema>_meta.copy_usage (a schema of its own, so it never shows among the student's tables).
    @property
    def _meta(self) -> str:
        return _ident(f"{self.schema}_meta")

    @property
    def _usage(self) -> Any:
        return pgsql.Identifier(self._meta, "copy_usage")

    def _meta_exists(self, conn: Any) -> bool:
        return conn.execute("SELECT to_regclass(%s) IS NOT NULL", (f"{self._meta}.copy_usage",)).fetchone()[0]

    def _ensure_meta(self, conn: Any) -> None:
        if self._meta_ready:
            return
        if not self._meta_exists(conn):
            conn.execute(pgsql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(pgsql.Identifier(self._meta)))
            conn.execute(pgsql.SQL("CREATE TABLE IF NOT EXISTS {} (schema_name text PRIMARY KEY, "
                                   "user_id text NOT NULL, copy_key text NOT NULL, "
                                   "last_used timestamptz NOT NULL DEFAULT now())").format(self._usage))
            conn.commit()
        self._meta_ready = True

    def copy_schema(self, user_id: str, key: str) -> str:
        base = self.sandbox_schema(user_id) + "__"
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:6]
        room = 63 - len(base) - len(digest) - 1
        if room < 4:
            raise ValueError(f"schema name too long for the copy of {key!r}")
        slug = re.sub(r"[^a-z0-9_]", "_", key.lower())[:room]
        return _ident(f"{base}{slug}_{digest}")

    def _record_use(self, conn: Any, copy: Sandbox) -> None:
        """Store the time of the last use (inside the caller's transaction)."""
        conn.execute(pgsql.SQL("INSERT INTO {} (schema_name, user_id, copy_key, last_used) "
                               "VALUES (%s, %s, %s, now()) ON CONFLICT (schema_name) "
                               "DO UPDATE SET last_used = now()").format(self._usage),
                     (copy.location, copy.user_id, copy.copy_key))

    def _touch(self, session: Sandbox) -> None:
        if session.copy_key is None:
            return
        try:
            with self._conn() as conn:
                self._ensure_meta(conn)
                self._record_use(conn, session)
                conn.commit()
        except psycopg.Error:           # the time of use is not worth an error shown to the student
            pass

    def _fill_copy(self, copy: Sandbox, *, drop: bool) -> None:
        """Make the copy (drop: anew) with all datasets and record the time of use."""
        self._replace_schema(copy.location, self._role_for(copy), self._create_in_schema, drop=drop,
                             before_commit=lambda conn: self._record_use(conn, copy))

    def _make_copy(self, copy: Sandbox) -> None:
        try:
            self._fill_copy(copy, drop=False)
        except (psycopg.errors.DuplicateSchema, psycopg.errors.UniqueViolation):
            pass                                # made at the same moment by another tab of the same user

    def example_copy(self, user_id: str, key: str, *, create: bool = True) -> Sandbox | None:
        """The user's lasting copy of one example / exercise; made with all datasets on first use."""
        copy = Sandbox(user_id, self.copy_schema(user_id, key), copy_key=key)
        with self._conn() as conn:
            self._ensure_meta(conn)
            if self._schema_present(conn, copy.location):
                return copy
        if not create:
            return None
        self._make_copy(copy)
        return copy

    def _prepare_copy(self, copy: Sandbox) -> None:
        """Before a run: re-create the copy if it disappeared (e.g. dropped by the cleanup while the page
        was open) and record the time of use."""
        self._check_copy(copy)
        with self._conn() as conn:
            self._ensure_meta(conn)
            if self._schema_present(conn, copy.location):
                self._record_use(conn, copy)
                conn.commit()
                return
        self._make_copy(copy)

    @staticmethod
    def _schema_present(conn: Any, schema: str) -> bool:
        return conn.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s", (schema,)).fetchone() is not None

    def _check_copy(self, copy: Sandbox) -> None:
        if copy.copy_key is None or not _ident(copy.location).startswith(self.schema + "_sb_"):
            raise ValueError(f"not an example copy: {copy.location}")

    def reset_copy(self, copy: Sandbox) -> None:
        """Restore the copy to the original data (Reset data)."""
        self._check_copy(copy)
        with self._conn() as conn:
            self._ensure_meta(conn)
        self._fill_copy(copy, drop=True)

    def _copies(self, conn: Any, user_id: str | None = None, older_than_days: float | None = None
                ) -> list[tuple[str, int]]:
        """(schema, size in bytes) of existing copies, optionally of one user / not used for N days."""
        if not self._meta_exists(conn):
            return []
        query = pgsql.SQL(
            "SELECT u.schema_name, COALESCE((SELECT sum(pg_total_relation_size(c.oid)) FROM pg_class c "
            "  WHERE c.relnamespace = n.oid AND c.relkind IN ('r', 'm')), 0)::bigint "
            "FROM {} u JOIN pg_namespace n ON n.nspname = u.schema_name "
            "WHERE u.schema_name LIKE %s AND (%s::text IS NULL OR u.user_id = %s) "
            "AND (%s::float8 IS NULL OR u.last_used < now() - make_interval(secs => %s::float8 * 86400)) "
            "ORDER BY 1").format(self._usage)
        prefix = self.schema.replace("_", r"\_") + r"\_sb\_%"
        return [(r[0], int(r[1])) for r in conn.execute(
            query, (prefix, user_id, user_id, older_than_days, older_than_days))]

    def _drop_copies(self, conn: Any, copies: list[tuple[str, int]]) -> CopyStats:
        out = CopyStats()
        for schema, size in copies:
            if schema in self.open_locations:
                continue
            try:
                conn.execute("SET LOCAL lock_timeout = 2000")
                conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(pgsql.Identifier(_ident(schema))))
                conn.execute(pgsql.SQL("DELETE FROM {} WHERE schema_name = %s").format(self._usage), (schema,))
                conn.commit()
            except psycopg.errors.LockNotAvailable:      # in use right now: next time
                conn.rollback()
                continue
            out.count += 1
            out.bytes += size
        return out

    def drop_copies(self, user_id: str) -> CopyStats:
        with self._conn() as conn:
            return self._drop_copies(conn, self._copies(conn, user_id=user_id))

    def copy_stats(self, user_id: str | None = None) -> CopyStats:
        with self._conn() as conn:
            copies = self._copies(conn, user_id=user_id)
            conn.rollback()
        return CopyStats(len(copies), sum(size for _, size in copies))

    def cleanup_copies(self, max_age_days: float) -> CopyStats:
        """Drop copies not used for max_age_days (0 = never)."""
        if max_age_days <= 0:
            return CopyStats()
        with self._conn() as conn:
            out = self._drop_copies(conn, self._copies(conn, older_than_days=max_age_days))
            if self._meta_exists(conn):       # rows of copies dropped by hand
                conn.execute(pgsql.SQL("DELETE FROM {} u WHERE NOT EXISTS (SELECT 1 FROM pg_namespace n "
                                       "WHERE n.nspname = u.schema_name)").format(self._usage))
            conn.commit()
            return out

    def load_datasets(self, session: Sandbox, selected: list[str], with_data: bool = True) -> None:
        """Wipe the user's schema and fill it with the selected datasets ([] = an empty schema)."""
        schema = _ident(session.location)
        if session.pristine or not schema.startswith(self.schema + "_sb_"):
            raise ValueError(f"refusing to change schema {schema}")
        self._replace_schema(schema, self._role_for(session),
                             lambda conn, s: self._create_in_schema(conn, s, selected=selected, with_data=with_data),
                             drop=True)

    # ------------------------------------------------------------------ running SQL
    @staticmethod
    def _message(e: Exception) -> str:
        diag = getattr(e, "diag", None)
        if diag is not None and diag.message_primary:
            parts = [f"ERROR: {diag.message_primary}"]
            if diag.message_detail:
                parts.append(f"DETAIL: {diag.message_detail}")
            if diag.message_hint:
                parts.append(f"HINT: {diag.message_hint}")
            return "\n".join(parts)
        return str(e).strip()

    def run(self, sql: str, session: Sandbox, *, rollback: bool = False) -> list[StatementResult]:
        rollback = rollback or session.pristine
        if session.copy_key is not None:
            self._prepare_copy(session)
        results: list[StatementResult] = []
        index, stmt = 0, ""
        try:
            role = self._run_role(session)
            with self._conn(role) as conn:
                conn.execute(pgsql.SQL("SET search_path TO {}").format(pgsql.Identifier(_ident(session.location))))
                conn.execute(f"SET LOCAL statement_timeout = {int(self.timeout_s * 1000)}")
                tcl = TclEmulator() if rollback else None
                try:
                    for index, stmt in enumerate(split_sql(sql)):
                        if tcl is not None and is_tcl(stmt):
                            for inner in tcl.translate(stmt):
                                conn.execute(inner)
                            results.append(StatementResult(stmt, None, [], -1))
                            continue
                        with _Watchdog(conn, self.timeout_s + self.WATCHDOG_EXTRA_S):
                            cur = conn.execute(stmt)
                            if cur.description is not None:
                                cols = [d.name for d in cur.description]
                                rows = cur.fetchmany(self.max_rows + 1)
                                truncated = len(rows) > self.max_rows
                                rows = [tuple(r) for r in rows[:self.max_rows]]
                                results.append(StatementResult(stmt, cols, rows, len(rows), truncated))
                            else:
                                results.append(StatementResult(stmt, None, [], cur.rowcount))
                        if rollback and conn.info.transaction_status == psycopg.pq.TransactionStatus.IDLE:
                            # the statement ended the transaction (ABORT, …): a run that must be rolled back
                            # cannot go on outside it
                            raise SQLError("ERROR: this statement ends the transaction, which is not allowed here",
                                           stmt, index, results)
                except psycopg.Error as e:
                    conn.rollback()
                    timeout = isinstance(e, psycopg.errors.QueryCanceled)
                    msg = f"query interrupted: it ran longer than {self.timeout_s:g} s" if timeout else self._message(e)
                    raise SQLError(msg, stmt, index, results, timeout=timeout) from None
                if rollback:
                    conn.rollback()
                else:
                    conn.commit()
        except psycopg.OperationalError as e:
            raise SQLError(self._message(e), stmt, index, results) from None
        return results

    def open_session(self, session: Sandbox) -> "PostgresLiveSession":
        if session.pristine:
            raise ValueError("live sessions are not allowed on the pristine schema")
        if session.copy_key is not None:
            self._prepare_copy(session)
        return PostgresLiveSession(self, session)

    # ------------------------------------------------------------------ metadata
    def tables(self, session: Sandbox) -> list[TableInfo]:
        schema = session.location
        # the role's own connection: counting rows of a view runs the user's code
        with self._conn(self._run_role(session)) as conn:
            cols = conn.execute("""
                SELECT c.relname, a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull, c.relkind
                FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                JOIN pg_attribute a ON a.attrelid = c.oid
                WHERE n.nspname = %s AND c.relkind IN ('r', 'v', 'p', 'm') AND a.attnum > 0 AND NOT a.attisdropped
                ORDER BY c.relname, a.attnum""", (schema,)).fetchall()
            cons = conn.execute("""
                SELECT con.contype, tc.relname, rc.relname,
                  ARRAY(SELECT a.attname FROM unnest(con.conkey) WITH ORDINALITY k(n, o)
                        JOIN pg_attribute a ON a.attrelid = con.conrelid AND a.attnum = k.n ORDER BY k.o),
                  ARRAY(SELECT a.attname FROM unnest(con.confkey) WITH ORDINALITY k(n, o)
                        JOIN pg_attribute a ON a.attrelid = con.confrelid AND a.attnum = k.n ORDER BY k.o)
                FROM pg_constraint con JOIN pg_class tc ON tc.oid = con.conrelid
                JOIN pg_namespace n ON n.oid = tc.relnamespace
                LEFT JOIN pg_class rc ON rc.oid = con.confrelid
                WHERE n.nspname = %s AND con.contype IN ('p', 'f')""", (schema,)).fetchall()
            pks: dict[str, set[str]] = {}
            fks: dict[str, list[ForeignKey]] = {}
            for kind, table, ref, keycols, refcols in cons:
                if kind == "p":
                    pks.setdefault(table, set()).update(keycols)
                else:
                    fks.setdefault(table, []).append(ForeignKey(list(keycols), ref, list(refcols or [])))
            infos: dict[str, TableInfo] = {}
            for table, col, typ, notnull, relkind in cols:
                info = infos.setdefault(table, TableInfo(table, [], fks.get(table, []), relkind in ("v", "m")))
                fk = next(((f.ref_table, f.ref_columns[i]) for f in info.foreign_keys
                           for i, c in enumerate(f.columns) if c == col), None)
                info.columns.append(ColumnInfo(col, typ.upper(), col in pks.get(table, set()), fk, notnull))
            for info in infos.values():
                try:
                    info.row_count = conn.execute(pgsql.SQL("SELECT count(*) FROM {}.{}").format(
                        pgsql.Identifier(schema), pgsql.Identifier(info.name))).fetchone()[0]
                except psycopg.Error:
                    conn.rollback()
            conn.rollback()
            return sorted(infos.values(), key=lambda t: t.name)

    # ------------------------------------------------------------------ reset
    def reset(self, session: Sandbox, what: ResetKind) -> None:
        if session.pristine:
            raise ValueError("the pristine database cannot be reset")
        schema = _ident(session.location)
        if not schema.startswith(self.schema + "_sb_"):
            raise ValueError(f"refusing to reset schema {schema}")
        if what is ResetKind.ALL:
            self._replace_schema(schema, self._role_for(session), self._create_in_schema, drop=True)
            return
        # the role's own connection: TRUNCATE / INSERT fire the user's triggers
        with self._conn(self._run_role(session)) as conn:
            ident = pgsql.Identifier(schema)
            existing = {r[0]: r[1] for r in conn.execute(
                "SELECT c.relname, c.relkind FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = %s AND c.relkind IN ('r', 'v', 'm', 'p')", (schema,))}
            if what is ResetKind.DATA:
                present = [t for t in SAMPLE_TABLES if existing.get(t) == "r"]
                if present:
                    conn.execute(pgsql.SQL("TRUNCATE {} CASCADE").format(
                        pgsql.SQL(", ").join(pgsql.Identifier(schema, t) for t in present)))
                missing = [t for t in SAMPLE_TABLES if t not in existing]
                conn.execute(pgsql.SQL("SET LOCAL search_path TO {}").format(ident))
                if missing:
                    self._create_tables_only(conn, schema, missing)
                for stmt in split_sql(self.data_sql()):
                    conn.execute(stmt)
                self._analyze(conn, schema)
            elif what is ResetKind.STRUCTURE:
                for t in SAMPLE_TABLES:
                    if t in existing:
                        kind = "VIEW" if existing[t] in ("v", "m") else "TABLE"
                        conn.execute(pgsql.SQL(f"DROP {kind} IF EXISTS {{}} CASCADE").format(pgsql.Identifier(schema, t)))
                self._create_in_schema(conn, schema)
            elif what is ResetKind.OWN_OBJECTS:
                for name, kind in existing.items():
                    if name in SAMPLE_TABLES:
                        continue
                    word = {"v": "VIEW", "m": "MATERIALIZED VIEW"}.get(kind, "TABLE")
                    conn.execute(pgsql.SQL(f"DROP {word} IF EXISTS {{}} CASCADE").format(pgsql.Identifier(schema, name)))
            conn.commit()

    def _create_tables_only(self, conn: Any, schema: str, tables: list[str]) -> None:
        script = self.schema_sql()
        has_coll = conn.execute("SELECT 1 FROM pg_collation c JOIN pg_namespace n ON n.oid = c.collnamespace "
                                "WHERE n.nspname = %s AND c.collname = 'cs'", (schema,)).fetchone()
        if not has_coll:
            script = script.replace(" COLLATE cs", "")
        for stmt in split_sql(script):
            if any(re.search(rf"CREATE TABLE {t}\b", stmt) for t in tables):
                conn.execute(stmt)

    # ------------------------------------------------------------------ misc
    def supports(self, feature: str) -> bool:
        return True

    def describe(self) -> str:
        if self.label:
            return self.label
        p = self.params
        return f"PostgreSQL {p['user']}@{p['host']}:{p['port']}/{p['dbname']} (schema {self.schema})"


class PostgresLiveSession:
    """An open connection in autocommit mode; BEGIN … COMMIT / ROLLBACK typed by the user span several runs."""

    LOCK_WAIT_MS = 30000     # a row locked by the other session: wait as PostgreSQL does (the other session
                             # can end its transaction meanwhile), at most this long; deadlocks end sooner

    def __init__(self, engine: PostgresEngine, session: Sandbox) -> None:
        self.engine = engine
        try:
            role = engine._run_role(session)
            params = engine.params if role is None else {**engine.params, "user": role,
                                                         "password": engine._role_password(role)}
            self.conn = psycopg.connect(**params, connect_timeout=5, autocommit=True)
            self.conn.execute(pgsql.SQL("SET search_path TO {}").format(pgsql.Identifier(_ident(session.location))))
            # the server-side limit covers the lock wait; the watchdog stops real work after timeout_s
            self.conn.execute(f"SET statement_timeout = {max(int(engine.timeout_s * 1000), self.LOCK_WAIT_MS + 2000)}")
            self.conn.execute(f"SET lock_timeout = {self.LOCK_WAIT_MS}")
            self.pid = self.conn.info.backend_pid
        except psycopg.Error as e:
            raise SQLError(engine._message(e)) from None
        self.session = session
        self.closed = False
        engine.open_locations.add(session.location)

    @property
    def in_transaction(self) -> bool:
        return self.conn.info.transaction_status != psycopg.pq.TransactionStatus.IDLE

    def run(self, sql: str) -> list[StatementResult]:
        self.engine._touch(self.session)
        results: list[StatementResult] = []
        index, stmt = 0, ""
        try:
            for index, stmt in enumerate(split_sql(sql)):
                with _Watchdog(self.conn, self.engine.timeout_s + self.engine.WATCHDOG_EXTRA_S,
                               waiting=self._waits_for_lock, max_wait_s=self.LOCK_WAIT_MS / 1000):
                    cur = self.conn.execute(stmt)
                    if cur.description is not None:
                        rows = cur.fetchmany(self.engine.max_rows + 1)
                        truncated = len(rows) > self.engine.max_rows
                        rows = [tuple(r) for r in rows[:self.engine.max_rows]]
                        results.append(StatementResult(stmt, [d.name for d in cur.description], rows, len(rows),
                                                       truncated))
                    else:
                        results.append(StatementResult(stmt, None, [], cur.rowcount))
        except psycopg.Error as e:
            locked = isinstance(e, psycopg.errors.LockNotAvailable)
            timeout = isinstance(e, psycopg.errors.QueryCanceled) and not locked
            msg = (f"query interrupted: it ran longer than {self.engine.timeout_s:g} s" if timeout
                   else self.engine._message(e))
            raise SQLError(msg, stmt, index, results, timeout=timeout, locked=locked) from None
        return results

    def _waits_for_lock(self) -> bool:
        """Is the statement of this session waiting for a lock (not working)? Asked on the application's connection."""
        with self.engine._conn() as conn:
            row = conn.execute("SELECT wait_event_type FROM pg_stat_activity WHERE pid = %s", (self.pid,)).fetchone()
        return bool(row) and row[0] == "Lock"

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        try:
            if self.in_transaction:
                self.conn.rollback()
        finally:
            self.conn.close()
            self.engine.open_locations.remove(self.session.location)
