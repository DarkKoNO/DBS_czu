"""Checks a student's solution of an exercise against the reference solution.

Both run in the user's sandbox and are rolled back, so checking never changes data.
Column names are not compared (aliases are up to the student), only the number of
columns and the values; numbers are compared normalized (80 == 80.0).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, replace

from .content.model import Exercise
from .db.engine import Engine, Sandbox, SQLError, StatementResult, normalize_value, strip_marks


@dataclass
class CheckResult:
    ok: bool
    code: str                               # i18n key: check.correct, check.more_rows, ...
    params: dict = field(default_factory=dict)
    extra_rows: list[tuple] = field(default_factory=list)     # in the student's result only
    missing_rows: list[tuple] = field(default_factory=list)   # in the reference only
    columns: list[str] = field(default_factory=list)          # student's column names
    rows: list[tuple] = field(default_factory=list)           # student's result
    error: str | None = None
    ra_error: tuple | None = None                # (RAError, source) – formatted by the page in the user's language


def _norm(row: tuple) -> tuple:
    return tuple(normalize_value(v) for v in row)


def _sort_key(row: tuple) -> tuple:
    return tuple((v is None, type(v).__name__, v if v is not None else 0) for v in row)


def compare(student: list[tuple], reference: list[tuple], ncols_student: int, ncols_reference: int,
            ordered: bool) -> CheckResult:
    if ncols_student != ncols_reference:
        return CheckResult(False, "check.columns", {"got": ncols_student, "expected": ncols_reference})
    s = [_norm(r) for r in student]
    r = [_norm(x) for x in reference]
    cs, cr = Counter(s), Counter(r)
    if cs == cr:
        if ordered and s != r:
            return CheckResult(False, "check.order")
        return CheckResult(True, "check.correct")
    extra = list((cs - cr).elements())
    missing = list((cr - cs).elements())
    extra.sort(key=_sort_key)
    missing.sort(key=_sort_key)
    diff = len(s) - len(r)
    if not missing:
        code, params = "check.more_rows", {"n": diff}
    elif not extra:
        code, params = "check.missing_rows", {"n": -diff}
    else:
        code, params = "check.different_rows", {"extra": len(extra), "missing": len(missing)}
    return CheckResult(False, code, params, extra, missing)


def _last_table(results: list[StatementResult]) -> StatementResult | None:
    for r in reversed(results):
        if r.returns_rows:
            return r
    return None


def _evaluate(engine: Engine, sandbox: Sandbox, sql: str, check_query: str | None) -> StatementResult | None:
    script = strip_marks(sql)
    if check_query:
        script = f"{script}\n;\n{check_query}"
    results = engine.run(script, sandbox, rollback=True)
    return results[-1] if check_query and results else _last_table(results)


def _same_attribute_order(mine: list[str], ref: list[str], rows: list[tuple]) -> list[tuple]:
    """A relation has no column order: PAT[PNA,PID] and PAT[PID,PNA] are the same relation.
    When both results have the same attribute names, the student's columns are put in the reference order."""
    low_m, low_r = [c.lower() for c in mine], [c.lower() for c in ref]
    if low_m == low_r or sorted(low_m) != sorted(low_r) or len(set(low_m)) != len(low_m):
        return rows
    idx = [low_m.index(c) for c in low_r]
    return [tuple(r[i] for i in idx) for r in rows]


def check(engine: Engine, sandbox: Sandbox, exercise: Exercise, student_sql: str) -> CheckResult:
    if not student_sql.strip():
        return CheckResult(False, "check.empty")
    exercise = exercise.for_engine(engine.name)      # SQLite may have its own reference solution
    is_ra = exercise.language == "ra"
    if is_ra:
        # relational algebra: both the answer and the reference solution are translated to SQL
        from . import ra
        try:
            student_sql = ra.to_sql(engine, sandbox, student_sql).sql
        except ra.RAError as e:
            return CheckResult(False, "check.ra_error", ra_error=(e, student_sql))
        try:
            ref_sql = ra.to_sql(engine, sandbox, exercise.solution).sql
        except ra.RAError as e:
            return CheckResult(False, "check.reference_error", error=f"{e.key} {e.params}")
        exercise = replace(exercise, solution=ref_sql, language="sql")
    try:
        mine = _evaluate(engine, sandbox, student_sql, exercise.check_query)
    except SQLError as e:
        return CheckResult(False, "check.error", error=e.message)
    if mine is None or not mine.returns_rows:
        return CheckResult(False, "check.no_table")
    try:
        ref = _evaluate(engine, sandbox, exercise.solution, exercise.check_query)
    except SQLError as e:     # broken content - shown to the student, caught by tests
        return CheckResult(False, "check.reference_error", error=e.message)
    rows = mine.rows
    if is_ra:
        rows = _same_attribute_order(mine.columns or [], ref.columns or [], rows)
    result = compare(rows, ref.rows, len(mine.columns or []), len(ref.columns or []),
                     exercise.check == "ordered")
    result.columns = list(mine.columns or [])
    result.rows = mine.rows
    return result
