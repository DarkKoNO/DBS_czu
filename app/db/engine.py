"""Database abstraction used by the whole application.

The UI never touches a database directly; it only calls an `Engine`.
"""
from __future__ import annotations

import datetime
import decimal
import enum
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

DB_DIR = Path(__file__).resolve().parent

# Sample datasets (app/db/datasets/<name>/): cinema (SQL pages), hospital (relational algebra pages) …
from . import datasets as _datasets          # noqa: E402  (needs nothing from this module)

DATASETS: dict[str, list[str]] = {name: ds.tables for name, ds in _datasets.load().items()}
SAMPLE_TABLES = [t for tables in DATASETS.values() for t in tables]


def dataset_of(table: str) -> str | None:
    for name, tables in DATASETS.items():
        if table.lower() in tables:
            return name
    return None


def missing_dataset_tables(existing: set[str]) -> list[str]:
    """Tables of datasets that are completely missing (the pristine database of an older version)."""
    existing = {t.lower() for t in existing}
    return [t for tables in DATASETS.values() if not existing & set(tables) for t in tables]


def data_statements(tables: list[str] | None = None) -> list[str]:
    """INSERT statements of the datasets, optionally only for the given tables."""
    stmts = split_sql(_datasets.data_script())
    if tables is None:
        return stmts
    wanted = {t.lower() for t in tables}
    out = []
    for s in stmts:
        m = re.match(r"\s*INSERT\s+INTO\s+(\w+)", strip_comments(s), re.I)
        if m and m.group(1).lower() in wanted:
            out.append(s)
    return out


class ResetKind(enum.Enum):
    DATA = "data"                 # original rows, structure untouched
    STRUCTURE = "structure"       # drop + recreate the sample tables (with data)
    OWN_OBJECTS = "own_objects"   # drop tables / views created by the user
    ALL = "all"                   # whole sandbox to the initial state


@dataclass
class Sandbox:
    """A user's own copy of the sample database (or the read-only pristine instance).

    copy_key: set for the user's own lasting copy of one example / exercise (engine.example_copy);
    every run in such a copy records the time of its last use (cleanup of unused copies)."""
    user_id: str
    location: str                 # SQLite: file path, PostgreSQL: schema name
    pristine: bool = False
    copy_key: str | None = None


@dataclass
class CopyStats:
    """Number and size of example copies (Settings, cleanup)."""
    count: int = 0
    bytes: int = 0


@dataclass
class StatementResult:
    sql: str
    columns: list[str] | None = None     # None = statement returns no rows
    rows: list[tuple] = field(default_factory=list)
    rowcount: int = -1
    truncated: bool = False

    @property
    def returns_rows(self) -> bool:
        return self.columns is not None


class SQLError(Exception):
    """Error reported by the database (the message is shown to the student)."""

    def __init__(self, message: str, sql: str = "", index: int = 0,
                 results: list[StatementResult] | None = None, timeout: bool = False,
                 locked: bool = False):
        super().__init__(message)
        self.message = message
        self.sql = sql
        self.index = index
        self.results = results or []
        self.timeout = timeout
        self.locked = locked              # waiting for a lock held by another session


@dataclass
class ColumnInfo:
    name: str
    type: str
    pk: bool = False
    fk: tuple[str, str] | None = None    # (table, column)
    not_null: bool = False


@dataclass
class ForeignKey:
    columns: list[str]
    ref_table: str
    ref_columns: list[str]


@dataclass
class TableInfo:
    name: str
    columns: list[ColumnInfo]
    foreign_keys: list[ForeignKey] = field(default_factory=list)
    is_view: bool = False
    row_count: int | None = None


class OpenLocations:
    """Databases (file / schema) with an open live session: the cleanup of copies leaves them alone."""

    def __init__(self) -> None:
        self._count: dict[str, int] = {}
        self._lock = threading.Lock()

    def add(self, location: str) -> None:
        with self._lock:
            self._count[location] = self._count.get(location, 0) + 1

    def remove(self, location: str) -> None:
        with self._lock:
            n = self._count.get(location, 0) - 1
            if n > 0:
                self._count[location] = n
            else:
                self._count.pop(location, None)

    def __contains__(self, location: object) -> bool:
        with self._lock:
            return location in self._count


class LiveSession(Protocol):
    """One open connection that keeps its transaction between runs (TCL pages: sessions A and B)."""

    def run(self, sql: str) -> list[StatementResult]: ...
    @property
    def in_transaction(self) -> bool: ...
    def close(self) -> None: ...


class Engine(Protocol):
    name: str                                    # "sqlite" | "postgres"

    def run(self, sql: str, session: Sandbox, *, rollback: bool = False) -> list[StatementResult]: ...
    def open_session(self, session: Sandbox) -> LiveSession: ...
    def tables(self, session: Sandbox) -> list[TableInfo]: ...
    def create_sandbox(self, user_id: str) -> Sandbox: ...
    def pristine(self) -> Sandbox: ...
    def reset(self, session: Sandbox, what: ResetKind) -> None: ...
    def load_datasets(self, session: Sandbox, selected: list[str], with_data: bool = True) -> None: ...
    def drop_sandbox(self, user_id: str) -> None: ...          # also drops the user's example copies
    def rename_user(self, old: str, new: str) -> None: ...     # one user's data -> the first administrator
    # the user's lasting copy of one example / exercise (made on the first Run, kept until reset / cleanup)
    def example_copy(self, user_id: str, key: str, *, create: bool = True) -> Sandbox | None: ...
    def reset_copy(self, copy: Sandbox) -> None: ...
    def drop_copies(self, user_id: str) -> CopyStats: ...
    def copy_stats(self, user_id: str | None = None) -> CopyStats: ...
    def cleanup_copies(self, max_age_days: float) -> CopyStats: ...   # spares copies open in a live session
    def supports(self, feature: str) -> bool: ...
    def describe(self) -> str: ...


# ------------------------------------------------------------------ SQL helpers
MARK = re.compile(r"\{\{(\w+)\|(.*?)\}\}", re.S)


def strip_marks(sql: str) -> str:
    """Remove colour marks {{g|...}} used in example SQL."""
    return MARK.sub(lambda m: m.group(2), sql)


def split_sql(sql: str) -> list[str]:
    """Split a script into statements on ';' outside of quotes, comments and $$ blocks.
    Comment-only pieces are dropped."""
    out: list[str] = []
    buf: list[str] = []
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        if ch in ("'", '"'):
            j = i + 1
            while j < n:
                if sql[j] == ch:
                    if j + 1 < n and sql[j + 1] == ch:   # doubled quote = escaped
                        j += 2
                        continue
                    break
                j += 1
            buf.append(sql[i:j + 1])
            i = j + 1
            continue
        if ch == "-" and nxt == "-":
            j = sql.find("\n", i)
            j = n if j < 0 else j
            buf.append(sql[i:j])
            i = j
            continue
        if ch == "/" and nxt == "*":
            j = sql.find("*/", i + 2)
            j = n if j < 0 else j + 2
            buf.append(sql[i:j])
            i = j
            continue
        if ch == "$":
            m = re.match(r"\$[A-Za-z_]*\$", sql[i:])
            if m:
                tag = m.group(0)
                j = sql.find(tag, i + len(tag))
                j = n if j < 0 else j + len(tag)
                buf.append(sql[i:j])
                i = j
                continue
        if ch == ";":
            out.append("".join(buf))
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    out.append("".join(buf))
    return [s.strip() for s in out if strip_comments(s).strip()]


def strip_comments(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return "\n".join(line.split("--", 1)[0] if "'" not in line else line for line in sql.splitlines())


def skip_leading_comments(sql: str) -> str:
    """The statement without leading white space and comments (-- …, nested /* … */).

    Unlike strip_comments this never keeps a comment, so a quote inside it cannot hide the first keyword
    (a hidden COMMIT would end the transaction of a run that must be rolled back)."""
    i, n = 0, len(sql)
    while i < n:
        if sql[i].isspace():
            i += 1
        elif sql.startswith("--", i):
            end = sql.find("\n", i)
            i = n if end < 0 else end + 1
        elif sql.startswith("/*", i):
            depth, i = 1, i + 2
            while i < n and depth:
                if sql.startswith("/*", i):
                    depth, i = depth + 1, i + 2
                elif sql.startswith("*/", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
        else:
            break
    return sql[i:]


def first_keyword(sql: str) -> str:
    m = re.match(r"([A-Za-z]+)", skip_leading_comments(sql))
    return m.group(1).upper() if m else ""


TCL_KEYWORDS = {"BEGIN", "COMMIT", "ROLLBACK", "END", "START", "SAVEPOINT", "RELEASE"}


def is_tcl(sql: str) -> bool:
    return first_keyword(sql) in TCL_KEYWORDS


_ROLLBACK_TO = re.compile(r"\s*ROLLBACK\s+(?:WORK\s+|TRANSACTION\s+)?TO(?:\s|$)", re.I)


class TclEmulator:
    """Transaction commands inside a run that is rolled back at the end (examples, exercise checks).

    The real transaction must never end, so the user's BEGIN / COMMIT / ROLLBACK are mapped to an
    internal savepoint; SAVEPOINT, ROLLBACK TO and RELEASE run as they are. Thanks to this a checked
    solution behaves like the real one (e.g. ROLLBACK really undoes the changes) and nothing is stored.
    """
    MARK = "_st_tx"

    def __init__(self) -> None:
        self.open = False

    def translate(self, stmt: str) -> list[str]:
        kw = first_keyword(stmt)
        if kw in ("BEGIN", "START"):
            if self.open:
                return []
            self.open = True
            return [f"SAVEPOINT {self.MARK}"]
        if kw in ("COMMIT", "END"):
            if not self.open:
                return []
            self.open = False
            return [f"RELEASE SAVEPOINT {self.MARK}"]
        if kw == "ROLLBACK" and not _ROLLBACK_TO.match(skip_leading_comments(stmt)):
            if not self.open:
                return []
            self.open = False
            return [f"ROLLBACK TO SAVEPOINT {self.MARK}", f"RELEASE SAVEPOINT {self.MARK}"]
        return [stmt]


def changes_data(sql: str) -> bool:
    """True if the statement may change data or structure (used to refresh table windows)."""
    return first_keyword(sql) not in {"SELECT", "WITH", "VALUES", "EXPLAIN", "SHOW", "TABLE"}


# ------------------------------------------------------------------ values
def format_value(v: Any) -> str | None:
    """Text shown in result tables (None = NULL). Same rules as the document generator."""
    if v is None:
        return None
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, decimal.Decimal):
        s = format(v, "f")
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return s
    if isinstance(v, float):
        if v.is_integer() and abs(v) < 1e15:
            return str(int(v))
        s = f"{v:.10f}".rstrip("0").rstrip(".")
        return s
    if isinstance(v, (datetime.date, datetime.datetime, datetime.time)):
        return v.isoformat(sep=" ") if isinstance(v, datetime.datetime) else v.isoformat()
    if isinstance(v, (bytes, bytearray, memoryview)):
        return "\\x" + bytes(v).hex()
    return str(v)


def normalize_value(v: Any) -> Any:
    """Value used for comparing results (80 == 80.0, Decimal == float, TRUE == 1)."""
    if v is None:
        return None
    if isinstance(v, bool):
        return float(int(v))
    if isinstance(v, (int, float, decimal.Decimal)):
        return round(float(v), 6)
    if isinstance(v, (datetime.date, datetime.datetime, datetime.time)):
        return format_value(v)
    return str(v)
