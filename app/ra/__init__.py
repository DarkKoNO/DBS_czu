"""Relational algebra (notation of the RA Query editor on the DBS portal): parser and translation to SQL.

The UI and the checker use `to_sql`: the expression is translated against the tables of the given
sandbox and the SQL then runs through the normal Engine – RA results are SQL results.
"""
from __future__ import annotations

from ..db.engine import Engine, Sandbox
from .errors import RAError
from .translate import Step, Translation, schema_from_tables, translate

__all__ = ["RAError", "Step", "Translation", "to_sql", "translate", "schema_from_tables", "clear_cache"]

_schemas: dict[tuple[int, str], dict] = {}


def clear_cache() -> None:
    _schemas.clear()


def schema(engine: Engine, sandbox: Sandbox) -> dict:
    """Tables and columns of the sandbox; the pristine database never changes, so it is cached."""
    key = (id(engine), sandbox.location)
    if sandbox.pristine and key in _schemas:
        return _schemas[key]
    result = schema_from_tables(engine.tables(sandbox))
    if sandbox.pristine:
        _schemas[key] = result
    return result


def to_sql(engine: Engine, sandbox: Sandbox, src: str) -> Translation:
    """Translate an RA program to SQL for this sandbox. Raises RAError."""
    return translate(src, schema(engine, sandbox))
