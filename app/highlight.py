"""Highlight rules for result tables (registry pattern).

A rule is a small dict in YAML, e.g.
    {rows: "year < 1940", color: green, else: removed}
    {groups: [director, year], only_duplicates: true}
    {cells: {column: salary_eur, where: "salary > 30000", color: yellow}}
    {cells: {column: "QUERY PLAN", contains: "Seq Scan", color: red}}   (plain text, e.g. for EXPLAIN)
SQL conditions are evaluated by the database, never by Python code from the content.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from .db.engine import format_value

COLORS = {"green": "g", "red": "r", "yellow": "y", "blue": "b", "orange": "o", "purple": "p",
          "teal": "t", "grey": "gr", "gray": "gr", "gold": "k"}
COLOR_KEYS = set(COLORS.values())
PALETTE = ["b", "o", "p", "t", "y", "g", "r", "gr"]       # same order as the document generator


def color_key(name: str | None) -> str | None:
    if name is None:
        return None
    name = str(name).strip().lower()
    if name in COLOR_KEYS:
        return name
    return COLORS.get(name)


@dataclass
class Styling:
    row_colors: list[str | None]
    strike: set[int] = field(default_factory=set)
    cells: dict[tuple[int, int], str] = field(default_factory=dict)

    @classmethod
    def empty(cls, n: int) -> "Styling":
        return cls([None] * n)


@dataclass
class TableContext:
    columns: list[str]
    rows: list[tuple]
    flags: dict[str, list[bool]]               # condition SQL -> truth value per row
    group_colors: "GroupColors"


class GroupColors:
    """Same key = same colour in all tables of a page. Colours follow the sorted keys."""

    def __init__(self) -> None:
        self.keys: dict[tuple[str, ...], set[tuple]] = {}
        self.colors: dict[tuple[str, ...], dict[tuple, str]] = {}

    @staticmethod
    def row_keys(columns: list[str], rows: list[tuple], keycols: list[str]) -> list[tuple]:
        idx = [columns.index(k) for k in keycols]
        return [tuple(format_value(r[i]) for i in idx) for r in rows]

    def collect(self, columns: list[str], rows: list[tuple], keycols: list[str], only_dups: bool) -> None:
        keys = self.row_keys(columns, rows, keycols)
        counts: dict[tuple, int] = {}
        for k in keys:
            counts[k] = counts.get(k, 0) + 1
        bucket = self.keys.setdefault(tuple(keycols), set())
        bucket.update(k for k in keys if not (only_dups and counts[k] < 2))
        self.colors.pop(tuple(keycols), None)

    def color(self, keycols: list[str], key: tuple) -> str | None:
        name = tuple(keycols)
        if name not in self.colors:
            ordered = sorted(self.keys.get(name, set()), key=lambda k: tuple("" if x is None else x for x in k))
            self.colors[name] = {k: PALETTE[i % len(PALETTE)] for i, k in enumerate(ordered)}
        return self.colors[name].get(key)


# ------------------------------------------------------------------ registry
@dataclass
class RuleType:
    validate: Callable[[dict, list[str]], None]          # (rule, errors) -> None
    conditions: Callable[[dict], list[str]]              # SQL conditions the rule needs
    apply: Callable[[dict, TableContext, Styling], None]
    collect: Callable[[dict, list[str], list[tuple], GroupColors], None] | None = None


REGISTRY: dict[str, RuleType] = {}


def register(key: str, rule: RuleType) -> None:
    REGISTRY[key] = rule


def rule_type(rule: dict) -> str | None:
    for key in rule:
        if key in REGISTRY:
            return key
    return None


# --- rows
def _rows_validate(rule: dict, errors: list[str]) -> None:
    if not isinstance(rule.get("rows"), str):
        errors.append("highlight 'rows' must be an SQL condition (text)")
    if rule.get("color") is not None and color_key(rule["color"]) is None:
        errors.append(f"unknown colour {rule['color']!r}")
    other = rule.get("else")
    if other not in (None, "removed") and color_key(other) is None:
        errors.append(f"highlight 'else' must be 'removed' or a colour, not {other!r}")


def _rows_apply(rule: dict, ctx: TableContext, st: Styling) -> None:
    flags = ctx.flags[rule["rows"]]
    color = color_key(rule.get("color", "green"))
    other = rule.get("else")
    for i, ok in enumerate(flags):
        if ok:
            st.row_colors[i] = color
        elif other == "removed":
            st.row_colors[i] = "r"
            st.strike.add(i)
        elif other:
            st.row_colors[i] = color_key(other)


register("rows", RuleType(_rows_validate, lambda r: [r["rows"]], _rows_apply))


# --- groups
def _groups_validate(rule: dict, errors: list[str]) -> None:
    g = rule.get("groups")
    if not (isinstance(g, list) and g and all(isinstance(x, str) for x in g)):
        errors.append("highlight 'groups' must be a list of column names")


def _groups_cols(rule: dict) -> list[str]:
    return list(rule["groups"])


def _groups_collect(rule: dict, columns: list[str], rows: list[tuple], gc: GroupColors) -> None:
    keycols = _groups_cols(rule)
    if all(k in columns for k in keycols):
        gc.collect(columns, rows, keycols, bool(rule.get("only_duplicates")))


def _groups_apply(rule: dict, ctx: TableContext, st: Styling) -> None:
    keycols = _groups_cols(rule)
    missing = [k for k in keycols if k not in ctx.columns]
    if missing:
        raise ValueError(f"highlight groups: column(s) {', '.join(missing)} not in the result")
    for i, key in enumerate(GroupColors.row_keys(ctx.columns, ctx.rows, keycols)):
        c = ctx.group_colors.color(keycols, key)
        if c:
            st.row_colors[i] = c


register("groups", RuleType(_groups_validate, lambda r: [], _groups_apply, _groups_collect))


# --- cells
def _cells_validate(rule: dict, errors: list[str]) -> None:
    c = rule.get("cells")
    if not isinstance(c, dict) or "column" not in c:
        errors.append("highlight 'cells' must be {column: ..., where: ..., color: ...}")
        return
    if c.get("color") is not None and color_key(c["color"]) is None:
        errors.append(f"unknown colour {c['color']!r}")
    has = c.get("contains")
    if has is not None and not (isinstance(has, str) or (isinstance(has, list) and all(isinstance(x, str) for x in has))):
        errors.append("highlight cells 'contains' must be a text or a list of texts")
    if has is not None and c.get("where"):
        errors.append("highlight cells: use either 'where' or 'contains'")


def _cells_conditions(rule: dict) -> list[str]:
    where = rule["cells"].get("where")
    return [where] if where else []


def _cells_apply(rule: dict, ctx: TableContext, st: Styling) -> None:
    spec = rule["cells"]
    cols = spec["column"] if isinstance(spec["column"], list) else [spec["column"]]
    color = color_key(spec.get("color", "yellow"))
    where = spec.get("where")
    flags = ctx.flags[where] if where else [True] * len(ctx.rows)
    has = spec.get("contains")
    has = [has] if isinstance(has, str) else has
    for col in cols:
        if col not in ctx.columns:
            raise ValueError(f"highlight cells: column {col!r} not in the result")
        j = ctx.columns.index(col)
        for i, ok in enumerate(flags):
            # contains: plain text matched in Python (EXPLAIN output cannot be wrapped in a subquery)
            if ok and (not has or any(h in (format_value(ctx.rows[i][j]) or "") for h in has)):
                st.cells[(i, j)] = color


register("cells", RuleType(_cells_validate, _cells_conditions, _cells_apply))


# ------------------------------------------------------------------ helpers
def validate_rules(rules: Any) -> list[str]:
    errors: list[str] = []
    if rules is None:
        return errors
    if not isinstance(rules, list):
        return ["highlight must be a list of rules"]
    for rule in rules:
        if not isinstance(rule, dict) or rule_type(rule) is None:
            errors.append(f"unknown highlight rule {rule!r} (known: {', '.join(REGISTRY)})")
            continue
        REGISTRY[rule_type(rule)].validate(rule, errors)
    return errors


def conditions(rules: list[dict]) -> list[str]:
    out: list[str] = []
    for rule in rules or []:
        for c in REGISTRY[rule_type(rule)].conditions(rule):
            if c not in out:
                out.append(c)
    return out


def collect_groups(rules: list[dict], columns: list[str], rows: list[tuple], gc: GroupColors) -> None:
    for rule in rules or []:
        rt = REGISTRY[rule_type(rule)]
        if rt.collect:
            rt.collect(rule, columns, rows, gc)


def apply_rules(rules: list[dict], ctx: TableContext) -> Styling:
    st = Styling.empty(len(ctx.rows))
    for rule in rules or []:
        REGISTRY[rule_type(rule)].apply(rule, ctx, st)
    return st


def truthy(v: Any) -> bool:
    return v not in (None, 0, False, "0", "f", "false")
