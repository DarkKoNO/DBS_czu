"""Computes the tables shown on topic pages (examples) together with their highlighting.

All database access goes through the Engine interface. Results from the pristine
database never change, so they are cached.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field

from . import highlight
from .content.model import Example, Step, StoredResult, TableSpec, Topic
from .db.engine import Engine, ResetKind, Sandbox, SQLError, StatementResult, split_sql, strip_marks


@dataclass
class TableData:
    columns: list[str] = field(default_factory=list)
    rows: list[tuple] = field(default_factory=list)
    styling: highlight.Styling | None = None
    error: str | None = None
    message: str | None = None          # e.g. "3 rows affected"
    truncated: bool = False
    stored: bool = False                # stored result (engine cannot run the example)
    empty_statement: bool = False       # statement without a result table


@dataclass
class StepResult:
    """Outcome of one step of a transaction scenario."""
    step: Step
    data: TableData | None = None      # table returned by the step (SELECT)
    rowcount: int | None = None        # statement without a table: affected rows (-1 = unknown / OK)
    error: str | None = None
    locked: bool = False               # the step waited for a lock of the other session


@dataclass
class PreparedExample:
    example: Example
    runnable: bool
    source: TableData | None = None
    result: TableData | None = None
    timeline: list[StepResult] | None = None    # transaction scenarios (example.steps)


_cache: dict[tuple, tuple[list[str], list[tuple], dict[str, list[bool]]]] = {}


def clear_cache() -> None:
    _cache.clear()
    _scenario_cache.clear()


def _clean(sql: str) -> str:
    return strip_marks(sql).strip().rstrip(";").strip()


def fetch(engine: Engine, sandbox: Sandbox, sql: str, conds: list[str]) -> tuple[list[str], list[tuple], dict[str, list[bool]]]:
    """Run sql; when conditions are given, also evaluate them for each row (by the database)."""
    key = (id(engine), sandbox.location, sql, tuple(conds)) if sandbox.pristine else None
    if key and key in _cache:
        return _cache[key]
    results = engine.run(strip_marks(sql), sandbox, rollback=sandbox.pristine)
    last = last_rows(results)
    if last is None:
        raise SQLError("the statement returns no table")
    cols, rows = last.columns or [], last.rows
    flags: dict[str, list[bool]] = {}
    if conds:
        extra = ", ".join(f"({c}) AS _hl{i}" for i, c in enumerate(conds))
        # a script (e.g. UPDATE …; SELECT …): run the earlier statements, wrap only the last query
        parts = split_sql(strip_marks(sql))
        prefix = "".join(p.strip().rstrip(";") + ";\n" for p in parts[:-1])
        wrapped = f"{prefix}SELECT _q.*, {extra} FROM ({_clean(parts[-1])}) AS _q"
        res = last_rows(engine.run(wrapped, sandbox, rollback=True))
        n = len(cols)
        rows = [tuple(r[:n]) for r in res.rows]
        for i, c in enumerate(conds):
            flags[c] = [highlight.truthy(r[n + i]) for r in res.rows]
    out = (cols, rows, flags)
    if key:
        _cache[key] = out
    return out


def last_rows(results: list[StatementResult]) -> StatementResult | None:
    for r in reversed(results):
        if r.returns_rows:
            return r
    return None


def stored_table(s: StoredResult) -> TableData:
    return TableData(list(s.columns), [tuple(r) for r in s.rows], highlight.Styling.empty(len(s.rows)),
                     error=s.error, message=s.message, stored=True,
                     empty_statement=bool(s.message) and not s.columns)


_scenario_cache: dict[tuple, list[StepResult]] = {}
_scenario_lock = threading.Lock()
SCENARIO_SANDBOX = "_scenario"


def run_scenario(engine: Engine, steps: list[Step]) -> list[StepResult]:
    """Run the steps with two real connections (sessions A and B) on a fresh copy of the sample data."""
    key = (id(engine), tuple((st.session, st.sql) for st in steps))
    if key in _scenario_cache:
        return _scenario_cache[key]
    with _scenario_lock:
        sandbox = engine.create_sandbox(SCENARIO_SANDBOX)
        engine.reset(sandbox, ResetKind.ALL)
        sessions = {"A": engine.open_session(sandbox), "B": engine.open_session(sandbox)}
        out: list[StepResult] = []
        try:
            for st in steps:
                res = StepResult(st)
                try:
                    results = sessions[st.session].run(strip_marks(st.sql))
                    last = results[-1] if results else None
                    if last is not None and last.returns_rows:
                        res.data = TableData(last.columns or [], last.rows, highlight.Styling.empty(len(last.rows)))
                    elif last is not None:
                        res.rowcount = last.rowcount
                except SQLError as e:
                    res.error, res.locked = e.message, getattr(e, "locked", False)
                out.append(res)
        finally:
            for sess in sessions.values():
                sess.close()
            engine.reset(sandbox, ResetKind.ALL)
    _scenario_cache[key] = out
    return out


def prepare_topic(engine: Engine, sandbox: Sandbox, topic: Topic) -> list[PreparedExample]:
    """Run every example of a topic and compute highlighting (two passes for group colours)."""
    gc = highlight.GroupColors()
    raw: list[tuple[PreparedExample, list[tuple[str, TableSpec, str, tuple | None]]]] = []
    for ex in topic.examples:
        runnable = ex.engines is None or engine.name in ex.engines
        prep = PreparedExample(ex, runnable)
        parts = []
        if ex.steps:
            if runnable:
                prep.timeline = run_scenario(engine, ex.steps)
            raw.append((prep, parts))
            continue
        if not runnable and ex.stored_result:
            prep.result = stored_table(ex.stored_result)
        specs = []
        if ex.source and ex.source.sql:
            # the source table is plain SQL, so it is shown even when the example itself needs another engine
            specs.append(("source", ex.source, ex.source.sql))
        if ex.show_result and runnable:
            specs.append(("result", ex.result, ex.sql))
        for slot, spec, sql in specs:
            try:
                if slot == "result" and ex.expect_error:
                    engine.run(strip_marks(sql), sandbox, rollback=True)
                    parts.append((slot, spec, sql, None))
                    setattr(prep, slot, TableData(error="(expected an error, but the statement succeeded)"))
                    continue
                if slot == "result" and not _returns_rows(engine, sandbox, sql):
                    setattr(prep, slot, _non_query(engine, sandbox, sql))
                    continue
                data = fetch(engine, sandbox, sql, highlight.conditions(spec.highlight))
                highlight.collect_groups(spec.highlight, data[0], data[1], gc)
                parts.append((slot, spec, sql, data))
            except SQLError as e:
                setattr(prep, slot, TableData(error=e.message))
        raw.append((prep, parts))

    out = []
    for prep, parts in raw:
        for slot, spec, sql, data in parts:
            if data is None:
                continue
            cols, rows, flags = data
            try:
                st = highlight.apply_rules(spec.highlight, highlight.TableContext(cols, rows, flags, gc))
                setattr(prep, slot, TableData(cols, rows, st))
            except (ValueError, KeyError) as e:
                setattr(prep, slot, TableData(cols, rows, highlight.Styling.empty(len(rows)),
                                              error=f"highlight error: {e}"))
        out.append(prep)
    return out


def _returns_rows(engine: Engine, sandbox: Sandbox, sql: str) -> bool:
    try:
        return last_rows(engine.run(strip_marks(sql), sandbox, rollback=True)) is not None
    except SQLError:
        return True        # let fetch() report the error


def _non_query(engine: Engine, sandbox: Sandbox, sql: str) -> TableData:
    results = engine.run(strip_marks(sql), sandbox, rollback=True)
    last = results[-1] if results else None
    msg = f"{last.rowcount} rows affected" if last and last.rowcount >= 0 else "OK"
    return TableData(message=msg, empty_statement=True)


def expected_error(engine: Engine, sandbox: Sandbox, sql: str) -> str | None:
    try:
        engine.run(strip_marks(sql), sandbox, rollback=True)
    except SQLError as e:
        return e.message
    return None


def query_sandbox(engine: Engine, sandbox: Sandbox, sql: str, limit: int | None = None) -> TableData:
    """Data of a table / query from the user's sandbox (floating windows)."""
    try:
        res = last_rows(engine.run(sql, sandbox))
    except SQLError as e:
        return TableData(error=e.message)
    if res is None:
        return TableData(message="OK", empty_statement=True)
    rows = res.rows if limit is None else res.rows[:limit]
    return TableData(res.columns or [], rows, highlight.Styling.empty(len(rows)), truncated=res.truncated)
