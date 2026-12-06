"""SQLite implementation of the Engine interface (default, works without any server)."""
from __future__ import annotations

import os
import re
import shutil
import sqlite3
import time
import uuid
from pathlib import Path

from . import collation, datasets
from .engine import (SAMPLE_TABLES, ColumnInfo, ForeignKey, ResetKind,
                     Sandbox, SQLError, StatementResult, TableInfo, TclEmulator, data_statements, is_tcl,
                     missing_dataset_tables, split_sql)

SAFE_PRAGMAS = {"table_info", "table_xinfo", "foreign_key_list", "index_list", "index_info",
                "foreign_keys", "case_sensitive_like", "collation_list", "table_list"}
SETTING_PRAGMAS = {"foreign_keys", "case_sensitive_like"}     # may be read, not changed (web mode)


def _safe_id(user_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "", user_id)[:64]
    return cleaned or "anonymous"


def _tmp_path(path: Path) -> Path:
    """A fresh temporary name next to path: a file left locked by an earlier attempt never blocks a new one."""
    return path.with_name(f"{path.stem}.{uuid.uuid4().hex[:8]}.tmp")


def _replace(tmp: Path, path: Path, attempts: int = 25, wait_s: float = 0.2) -> None:
    """os.replace with retries: on Windows a file may be held for a moment by OneDrive, an antivirus or a
    connection that is just closing (WinError 32 / 5). The temporary file is removed if it cannot be used."""
    try:
        for i in range(attempts):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if i == attempts - 1:
                    raise
                time.sleep(wait_s)
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def copy_database(source: Path, path: Path) -> Path:
    """Copy a database file over path (atomic: other connections never see a half-written file)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = _tmp_path(path)
    shutil.copyfile(source, tmp)
    _replace(tmp, path)
    return path


def create_database(path: Path, selected: list[str] | None = None, with_data: bool = True) -> Path:
    """Create a database file with the selected datasets (None = all; [] = empty), overwriting the file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = _tmp_path(path)
    conn = sqlite3.connect(str(tmp))
    conn.create_collation("cs", collation.compare)
    try:
        if selected is None or selected:
            conn.executescript(datasets.schema_script("sqlite", selected))
            if with_data:
                conn.executescript(datasets.data_script(selected))
        conn.commit()
    finally:
        conn.close()
    _replace(tmp, path)
    return path


class SQLiteEngine:
    name = "sqlite"

    def __init__(self, template_path: Path, sandbox_dir: Path, *, timeout_s: float = 5,
                 max_rows: int = 500, restricted: bool = False, scratch_dir: Path | None = None):
        """scratch_dir: where the throw-away copies ("<user>__<name>", e.g. the transaction console) live;
        local mode puts them outside the project folder, which may be synchronised by OneDrive."""
        self.template_path = Path(template_path)
        self.sandbox_dir = Path(sandbox_dir)
        self.scratch_dir = Path(scratch_dir) if scratch_dir else self.sandbox_dir
        self.timeout_s = timeout_s
        self.max_rows = max_rows
        self.restricted = restricted          # web mode: stricter authorizer
        if not self.template_path.exists() or self._missing_tables(self.template_path):
            self.create_template()      # the pristine copy holds no user data, it can always be rebuilt

    # ------------------------------------------------------------------ setup
    def schema_sql(self) -> str:
        return datasets.schema_script("sqlite")

    def data_sql(self) -> str:
        return datasets.data_script()

    def create_template(self, path: Path | None = None) -> Path:
        """Create a fresh sample database file from schema + data (overwrites)."""
        return create_database(Path(path or self.template_path))

    def _connect(self, path: Path | str, *, user: bool) -> sqlite3.Connection:
        conn = sqlite3.connect(str(path), autocommit=True, check_same_thread=False)
        conn.create_collation("cs", collation.compare)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA case_sensitive_like = ON")
        if user:
            conn.set_authorizer(self._authorizer)
            deadline = time.monotonic() + self.timeout_s
            conn.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 2000)
        return conn

    def _authorizer(self, action, arg1, arg2, dbname, source):
        if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH):
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_FUNCTION and arg2 and arg2.lower() == "load_extension":
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_PRAGMA and self.restricted:
            name = (arg1 or "").lower()
            if name not in SAFE_PRAGMAS or (arg2 is not None and name in SETTING_PRAGMAS):
                return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    # ------------------------------------------------------------------ sandboxes
    def pristine(self) -> Sandbox:
        return Sandbox("pristine", str(self.template_path), pristine=True)

    def sandbox_path(self, user_id: str) -> Path:
        sid = _safe_id(user_id)
        return (self.scratch_dir if "__" in sid else self.sandbox_dir) / f"{sid}.db"

    def create_sandbox(self, user_id: str) -> Sandbox:
        path = self.sandbox_path(user_id)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.template_path, path)
        return Sandbox(user_id, str(path))

    def load_datasets(self, session: Sandbox, selected: list[str], with_data: bool = True) -> None:
        """Wipe the user's database and fill it with the selected datasets ([] = an empty database)."""
        if session.pristine:
            raise ValueError("the teaching database cannot be changed")
        path = Path(session.location)
        if with_data and set(selected) == set(datasets.names()):
            copy_database(self.template_path, path)     # the template holds exactly that: a fast file copy
        else:
            create_database(path, selected, with_data)

    def _missing_tables(self, path: Path) -> list[str]:
        conn = sqlite3.connect(str(path))
        try:
            existing = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')")}
        finally:
            conn.close()
        return missing_dataset_tables(existing)

    def drop_sandbox(self, user_id: str) -> None:
        """Delete the user's database and its scratch copies (account deleted)."""
        sid = _safe_id(user_id)
        for f in [self.sandbox_path(user_id), *self.sandbox_dir.glob(f"{sid}__*.db"),
                  *self.scratch_dir.glob(f"{sid}__*.db")]:
            f.unlink(missing_ok=True)

    def cleanup_sandboxes(self, max_age_days: float, keep=None) -> int:
        """Delete sandbox files not used for max_age_days (web mode); keep(name) -> True spares a file."""
        if not self.sandbox_dir.exists():
            return 0
        limit = time.time() - max_age_days * 86400
        removed = 0
        for f in self.sandbox_dir.glob("*.db"):
            if keep is not None and keep(f.stem):
                continue
            if f.stat().st_mtime < limit:
                f.unlink(missing_ok=True)
                removed += 1
        return removed

    # ------------------------------------------------------------------ running SQL
    @staticmethod
    def _statements(sql: str) -> list[str]:
        """Split, then glue pieces that SQLite does not consider complete (e.g. triggers)."""
        out: list[str] = []
        buf = ""
        for piece in split_sql(sql):
            buf = f"{buf};\n{piece}" if buf else piece
            if sqlite3.complete_statement(buf + ";"):
                out.append(buf)
                buf = ""
        if buf:
            out.append(buf)
        return out

    def run(self, sql: str, session: Sandbox, *, rollback: bool = False) -> list[StatementResult]:
        if not session.pristine:
            Path(session.location).parent.mkdir(parents=True, exist_ok=True)
            if not Path(session.location).exists():
                self.create_sandbox(session.user_id)
        rollback = rollback or session.pristine
        conn = self._connect(session.location, user=True)
        results: list[StatementResult] = []
        statements = self._statements(sql)
        index = 0
        stmt = ""
        try:
            tcl = TclEmulator() if rollback else None
            if rollback:
                conn.execute("BEGIN")
            for index, stmt in enumerate(statements):
                if tcl is not None and is_tcl(stmt):
                    # never end the transaction in a checked / read-only run; emulate it with a savepoint
                    for inner in tcl.translate(stmt):
                        conn.execute(inner)
                    results.append(StatementResult(stmt, None, [], -1))
                    continue
                cur = conn.execute(stmt)
                if cur.description is not None:
                    cols = [d[0] for d in cur.description]
                    rows = cur.fetchmany(self.max_rows + 1)
                    truncated = len(rows) > self.max_rows
                    results.append(StatementResult(stmt, cols, [tuple(r) for r in rows[:self.max_rows]],
                                                   len(rows[:self.max_rows]), truncated))
                else:
                    results.append(StatementResult(stmt, None, [], cur.rowcount))
        except sqlite3.Error as e:
            msg = str(e)
            timeout = msg == "interrupted"
            if timeout:
                msg = f"query interrupted: it ran longer than {self.timeout_s:g} s"
            raise SQLError(msg, stmt, index, results, timeout=timeout) from None
        finally:
            try:
                if rollback and conn.in_transaction:
                    conn.execute("ROLLBACK")
            finally:
                conn.close()
        return results

    def open_session(self, session: Sandbox) -> "SQLiteLiveSession":
        if not session.pristine and not Path(session.location).exists():
            self.create_sandbox(session.user_id)
        return SQLiteLiveSession(self, session)

    # ------------------------------------------------------------------ metadata
    def tables(self, session: Sandbox) -> list[TableInfo]:
        conn = self._connect(session.location, user=False)
        try:
            out = []
            rows = conn.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') "
                                "AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
            for name, kind in rows:
                fks = conn.execute(f'PRAGMA foreign_key_list("{name}")').fetchall()
                fk_map: dict[int, ForeignKey] = {}
                col_fk: dict[str, tuple[str, str]] = {}
                pk_cache: dict[str, list[str]] = {}
                for (fid, seq, ref_table, from_col, to_col, *_rest) in fks:
                    if to_col is None:      # REFERENCES table  -> primary key of that table
                        if ref_table not in pk_cache:
                            info = conn.execute(f'PRAGMA table_info("{ref_table}")').fetchall()
                            pk_cache[ref_table] = [c[1] for c in sorted(info, key=lambda c: c[5]) if c[5]]
                        pks = pk_cache[ref_table]
                        to_col = pks[seq] if seq < len(pks) else from_col
                    fk = fk_map.setdefault(fid, ForeignKey([], ref_table, []))
                    fk.columns.append(from_col)
                    fk.ref_columns.append(to_col)
                    col_fk[from_col] = (ref_table, to_col)
                cols = []
                for (_cid, cname, ctype, notnull, _default, pk) in conn.execute(f'PRAGMA table_info("{name}")'):
                    cols.append(ColumnInfo(cname, ctype or "", bool(pk), col_fk.get(cname), bool(notnull)))
                try:
                    count = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
                except sqlite3.Error:
                    count = None
                out.append(TableInfo(name, cols, list(fk_map.values()), kind == "view", count))
            return out
        finally:
            conn.close()

    # ------------------------------------------------------------------ reset
    def reset(self, session: Sandbox, what: ResetKind) -> None:
        if session.pristine:
            raise ValueError("the pristine database cannot be reset")
        path = Path(session.location)
        if what is ResetKind.ALL or not path.exists():
            path.unlink(missing_ok=True)
            self.create_sandbox(session.user_id)
            return
        conn = self._connect(path, user=False)
        try:
            conn.execute("PRAGMA foreign_keys = OFF")
            existing = {r[0]: r[1] for r in conn.execute(
                "SELECT name, type FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' "
                "AND type IN ('table','view','index','trigger')")}
            conn.execute("BEGIN")
            try:
                if what is ResetKind.DATA:
                    for t in SAMPLE_TABLES:
                        if existing.get(t) == "table":
                            conn.execute(f'DELETE FROM "{t}"')
                    missing = [t for t in SAMPLE_TABLES if existing.get(t) != "table"]
                    if missing:
                        self._run_script(conn, self._schema_for(missing))
                    self._run_script(conn, self.data_sql())
                elif what is ResetKind.STRUCTURE:
                    for t in SAMPLE_TABLES:
                        kind = existing.get(t)
                        if kind in ("table", "view"):
                            conn.execute(f'DROP {kind.upper()} "{t}"')
                    self._run_script(conn, self.schema_sql())
                    self._run_script(conn, self.data_sql())
                elif what is ResetKind.OWN_OBJECTS:
                    for name, kind in existing.items():
                        if name in SAMPLE_TABLES or kind not in ("table", "view"):
                            continue
                        conn.execute(f'DROP {kind.upper()} IF EXISTS "{name}"')
                    # user indexes / triggers on sample tables
                    for name, kind in conn.execute(
                            "SELECT name, type FROM sqlite_master WHERE type IN ('index','trigger') "
                            "AND sql IS NOT NULL").fetchall():
                        conn.execute(f'DROP {kind.upper()} IF EXISTS "{name}"')
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise
        finally:
            conn.close()

    @staticmethod
    def _run_script(conn: sqlite3.Connection, script: str) -> None:
        for stmt in SQLiteEngine._statements(script):
            conn.execute(stmt)

    def _schema_for(self, tables: list[str]) -> str:
        parts = re.split(r"(?=CREATE TABLE)", self.schema_sql())
        return "\n".join(p for p in parts if any(re.match(rf"CREATE TABLE {t}\b", p) for t in tables))

    # ------------------------------------------------------------------ misc
    def supports(self, feature: str) -> bool:
        return feature in {"cte", "window", "upsert", "returning", "transactions"}

    def describe(self) -> str:
        return f"SQLite {sqlite3.sqlite_version} – {self.template_path}"


class SQLiteLiveSession:
    """An open connection whose transaction survives between runs (sessions A / B on TCL pages)."""

    LOCK_WAIT_S = 0.3        # SQLite locks the whole database; do not block the UI, report it instead

    def __init__(self, engine: SQLiteEngine, session: Sandbox) -> None:
        if session.pristine:
            raise ValueError("live sessions are not allowed on the pristine database")
        self.engine = engine
        self.deadline = 0.0
        conn = sqlite3.connect(session.location, autocommit=True, check_same_thread=False,
                               timeout=self.LOCK_WAIT_S)
        conn.create_collation("cs", collation.compare)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA case_sensitive_like = ON")
        conn.set_authorizer(engine._authorizer)
        conn.set_progress_handler(lambda: 1 if time.monotonic() > self.deadline else 0, 2000)
        self.conn = conn

    @property
    def in_transaction(self) -> bool:
        return self.conn.in_transaction

    def run(self, sql: str) -> list[StatementResult]:
        self.deadline = time.monotonic() + self.engine.timeout_s
        results: list[StatementResult] = []
        index, stmt = 0, ""
        try:
            for index, stmt in enumerate(self.engine._statements(sql)):
                cur = self.conn.execute(stmt)
                if cur.description is not None:
                    rows = cur.fetchmany(self.engine.max_rows + 1)
                    truncated = len(rows) > self.engine.max_rows
                    rows = [tuple(r) for r in rows[:self.engine.max_rows]]
                    results.append(StatementResult(stmt, [d[0] for d in cur.description], rows, len(rows), truncated))
                else:
                    results.append(StatementResult(stmt, None, [], cur.rowcount))
        except sqlite3.Error as e:
            msg = str(e)
            timeout = msg == "interrupted"
            if timeout:
                msg = f"query interrupted: it ran longer than {self.engine.timeout_s:g} s"
            raise SQLError(msg, stmt, index, results, timeout=timeout,
                           locked="locked" in msg) from None
        return results

    def close(self) -> None:
        try:
            if self.conn.in_transaction:
                self.conn.execute("ROLLBACK")
        finally:
            self.conn.close()
