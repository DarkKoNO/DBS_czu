"""PostgreSQL implementation of the Engine interface (optional, external server).

Layout inside the database:
- <pg_schema>                 pristine sample data (examples run here, always rolled back),
- <pg_schema>_sb_<user_id>    one schema per user sandbox.
The engine never creates, changes or drops anything outside these schemas.
"""
from __future__ import annotations

import hashlib
import re
from contextlib import contextmanager
from typing import Any, Iterator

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


class PostgresEngine:
    name = "postgres"

    def __init__(self, *, host: str, port: int, database: str, user: str, password: str,
                 schema: str = "sql_trainer", timeout_s: float = 5, max_rows: int = 500, label: str = ""):
        if psycopg is None:
            raise RuntimeError("psycopg is not installed")
        self.params = dict(host=host, port=port, dbname=database, user=user, password=password)
        self.label = label          # e.g. "PostgreSQL 19.0.0 (bundled, port 54329)" for describe()
        self.schema = _ident(schema.lower())
        self.timeout_s = timeout_s
        self.max_rows = max_rows
        self.open_locations = OpenLocations()
        self._meta_ready = False

    # ------------------------------------------------------------------ connections
    @contextmanager
    def _conn(self) -> Iterator[Any]:
        conn = psycopg.connect(**self.params, connect_timeout=5, autocommit=False)
        try:
            yield conn
        finally:
            conn.close()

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

    def initialize(self) -> None:
        """(Re)create the pristine schema with the sample data. Drops only that schema."""
        with self._conn() as conn:
            conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(pgsql.Identifier(self.schema)))
            conn.execute(pgsql.SQL("CREATE SCHEMA {}").format(pgsql.Identifier(self.schema)))
            self._create_in_schema(conn, self.schema)
            conn.commit()

    # ------------------------------------------------------------------ sandboxes
    def pristine(self) -> Sandbox:
        return Sandbox("pristine", self.schema, pristine=True)

    def sandbox_schema(self, user_id: str) -> str:
        uid = re.sub(r"[^a-z0-9_]", "", user_id.lower())[:63 - len(self.schema) - 4] or "anonymous"
        return _ident(f"{self.schema}_sb_{uid}")

    def create_sandbox(self, user_id: str) -> Sandbox:
        schema = self.sandbox_schema(user_id)
        with self._conn() as conn:
            exists = conn.execute("SELECT 1 FROM pg_namespace WHERE nspname = %s", (schema,)).fetchone()
            if not exists:
                conn.execute(pgsql.SQL("CREATE SCHEMA {}").format(pgsql.Identifier(schema)))
                self._create_in_schema(conn, schema)
                conn.commit()
        return Sandbox(user_id, schema)

    def drop_sandbox(self, user_id: str) -> None:
        """Drop the user's schema and all their example copies (account deleted)."""
        schema = self.sandbox_schema(user_id)
        with self._conn() as conn:
            names = [r[0] for r in conn.execute("SELECT nspname FROM pg_namespace WHERE nspname LIKE %s",
                                                (schema + "%",))]
            for name in names:
                if (name == schema or name.startswith(schema + "__")) and name.startswith(self.schema + "_sb_"):
                    conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(pgsql.Identifier(name)))
            if self._meta_exists(conn):
                conn.execute(pgsql.SQL("DELETE FROM {} WHERE user_id = %s").format(self._usage), (user_id,))
            conn.commit()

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

    def _fill_copy(self, conn: Any, copy: Sandbox, *, drop: bool) -> None:
        ident = pgsql.Identifier(copy.location)
        conn.execute("SET LOCAL lock_timeout = 5000")
        if drop:
            conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(ident))
        conn.execute(pgsql.SQL("CREATE SCHEMA {}").format(ident))
        self._create_in_schema(conn, copy.location)
        self._record_use(conn, copy)
        conn.commit()

    def example_copy(self, user_id: str, key: str, *, create: bool = True) -> Sandbox | None:
        """The user's lasting copy of one example / exercise; made with all datasets on first use."""
        copy = Sandbox(user_id, self.copy_schema(user_id, key), copy_key=key)
        with self._conn() as conn:
            self._ensure_meta(conn)
            if self._schema_present(conn, copy.location):
                return copy
            if not create:
                return None
            try:
                self._fill_copy(conn, copy, drop=False)
            except (psycopg.errors.DuplicateSchema, psycopg.errors.UniqueViolation):
                conn.rollback()                 # made at the same moment by another tab of the same user
        return copy

    def _prepare_copy(self, copy: Sandbox) -> None:
        """Before a run: re-create the copy if it disappeared (e.g. dropped by the cleanup while the page
        was open) and record the time of use - one connection."""
        self._check_copy(copy)
        with self._conn() as conn:
            self._ensure_meta(conn)
            if not self._schema_present(conn, copy.location):
                try:
                    self._fill_copy(conn, copy, drop=False)
                    return
                except (psycopg.errors.DuplicateSchema, psycopg.errors.UniqueViolation):
                    conn.rollback()
            self._record_use(conn, copy)
            conn.commit()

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
            self._fill_copy(conn, copy, drop=True)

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
        with self._conn() as conn:
            ident = pgsql.Identifier(schema)
            conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(ident))
            conn.execute(pgsql.SQL("CREATE SCHEMA {}").format(ident))
            self._create_in_schema(conn, schema, selected=selected, with_data=with_data)
            conn.commit()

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
            with self._conn() as conn:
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
                        cur = conn.execute(stmt)
                        if cur.description is not None:
                            cols = [d.name for d in cur.description]
                            rows = cur.fetchmany(self.max_rows + 1)
                            truncated = len(rows) > self.max_rows
                            rows = [tuple(r) for r in rows[:self.max_rows]]
                            results.append(StatementResult(stmt, cols, rows, len(rows), truncated))
                        else:
                            results.append(StatementResult(stmt, None, [], cur.rowcount))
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
        with self._conn() as conn:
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
        with self._conn() as conn:
            ident = pgsql.Identifier(schema)
            if what is ResetKind.ALL:
                conn.execute(pgsql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(ident))
                conn.execute(pgsql.SQL("CREATE SCHEMA {}").format(ident))
                self._create_in_schema(conn, schema)
            else:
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

    LOCK_WAIT_MS = 2000      # a row locked by the other session: wait a moment, then report it

    def __init__(self, engine: PostgresEngine, session: Sandbox) -> None:
        self.engine = engine
        try:
            self.conn = psycopg.connect(**engine.params, connect_timeout=5, autocommit=True)
            self.conn.execute(pgsql.SQL("SET search_path TO {}").format(pgsql.Identifier(_ident(session.location))))
            self.conn.execute(f"SET statement_timeout = {int(engine.timeout_s * 1000)}")
            self.conn.execute(f"SET lock_timeout = {self.LOCK_WAIT_MS}")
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
                cur = self.conn.execute(stmt)
                if cur.description is not None:
                    rows = cur.fetchmany(self.engine.max_rows + 1)
                    truncated = len(rows) > self.engine.max_rows
                    rows = [tuple(r) for r in rows[:self.engine.max_rows]]
                    results.append(StatementResult(stmt, [d.name for d in cur.description], rows, len(rows), truncated))
                else:
                    results.append(StatementResult(stmt, None, [], cur.rowcount))
        except psycopg.Error as e:
            locked = isinstance(e, psycopg.errors.LockNotAvailable)
            timeout = isinstance(e, psycopg.errors.QueryCanceled) and not locked
            msg = (f"query interrupted: it ran longer than {self.engine.timeout_s:g} s" if timeout
                   else self.engine._message(e))
            raise SQLError(msg, stmt, index, results, timeout=timeout, locked=locked) from None
        return results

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
