"""Checks a student's solution of an exercise against the reference solution.

Both run in the user's sandbox and are rolled back, so checking never changes data.
Column names are not compared (aliases are up to the student), only the number of
columns and the values; numbers are compared normalized (80 == 80.0).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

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


def check(engine: Engine, sandbox: Sandbox, exercise: Exercise, student_sql: str) -> CheckResult:
    if not student_sql.strip():
        return CheckResult(False, "check.empty")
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
    result = compare(mine.rows, ref.rows, len(mine.columns or []), len(ref.columns or []),
                     exercise.check == "ordered")
    result.columns = list(mine.columns or [])
    result.rows = mine.rows
    return result
