"""Translation of relational algebra (notation of the RA Query editor) to SQL.

The generated SQL is meant to be read by students, so it stays close to what they know from the
SQL pages: SELECT DISTINCT (a relation is a set), NATURAL JOIN, JOIN … ON, EXISTS / NOT EXISTS for
semijoins and antijoins, UNION / INTERSECT / EXCEPT and the double NOT EXISTS for division.
Steps 'X := expression' become common table expressions (WITH x AS (…)).

The SQL runs on both SQLite and PostgreSQL.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Callable

from .errors import RAError
from .parser import (Arith, AttrRef, Binary, BoolOp, Cmp, Const, Program, Projection, Relation, Selection,
                     parse)

RESERVED = {
    "all", "and", "any", "as", "asc", "between", "by", "case", "cast", "check", "collate", "column",
    "constraint", "create", "cross", "current_date", "current_time", "current_timestamp", "current_user",
    "default", "delete", "desc", "distinct", "do", "else", "end", "except", "exists", "false", "fetch", "for",
    "foreign", "from", "full", "grant", "group", "having", "in", "inner", "insert", "intersect", "into", "is",
    "join", "left", "like", "limit", "natural", "not", "null", "offset", "on", "only", "or", "order", "outer",
    "primary", "references", "right", "select", "set", "some", "table", "then", "to", "true", "union",
    "unique", "update", "user", "using", "values", "when", "where", "with", "window",
}
SET_SQL = {"union": "UNION", "intersect": "INTERSECT", "except": "EXCEPT"}
OP_SYMBOL = {"natural": "*", "lsemi": "<*", "rsemi": "*>", "lanti": "!<*", "ranti": "!*>", "product": "×",
             "union": "∪", "intersect": "∩", "except": "\\", "divide": "÷", "theta": "[ ]",
             "ltheta_semi": "< ]", "rtheta_semi": "[ >", "ltheta_anti": "!< ]", "rtheta_anti": "![ >"}

Schema = dict[str, tuple[str, list[tuple[str, str]]]]      # lower name -> (name, [(column, type)])


def q(name: str) -> str:
    """SQL identifier, quoted only when necessary."""
    if re.fullmatch(r"[a-z_][a-z0-9_]*", name) and name not in RESERVED:
        return name
    return '"' + name.replace('"', '""') + '"'


def _indent(text: str, n: int = 2) -> str:
    pad = " " * n
    return "\n".join(pad + line if line else line for line in text.splitlines())


def _and(*parts: str | None) -> str | None:
    parts = [p for p in parts if p]
    if not parts:
        return None
    if len(parts) > 1:
        # AND binds more strongly than OR: a condition with OR must keep its meaning inside the conjunction
        parts = [f"({p})" if " OR " in p and not p.lstrip().startswith(("EXISTS", "NOT EXISTS")) else p
                 for p in parts]
    return "\n  AND ".join(parts)


def _select(cols: list[str] | None, from_: str, where: str | None) -> str:
    sql = f"SELECT DISTINCT {', '.join(cols) if cols else '*'}\nFROM {from_}"
    if where:
        sql += f"\nWHERE {where}"
    return sql


_DATE_DMY = re.compile(r"^\s*(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})\s*$")
_DATE_MDY = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2})(?::(\d{2}))?)?\s*$")
_DATE_MON = re.compile(r"^\s*(\d{1,2})-([A-Za-z]{3})-(\d{4})\s*$")
_DATE_ISO = re.compile(r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?\s*$")
_MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def iso_date(text: str) -> str | None:
    """Dates as written on the course: '18.3.2012', '06/12/1995 00:00:00' (month/day, like PostgreSQL),
    '21-dec-2011' or '2012-03-18'. Returns 'YYYY-MM-DD' (with the time if it is not midnight)."""
    t = None
    if m := _DATE_DMY.match(text):
        d, mo, y = int(m[1]), int(m[2]), int(m[3])
    elif m := _DATE_MDY.match(text):
        mo, d, y = int(m[1]), int(m[2]), int(m[3])
        t = m[4] and (int(m[4]), int(m[5]), int(m[6] or 0))
    elif m := _DATE_MON.match(text):
        if m[2].lower() not in _MONTHS:
            return None
        d, mo, y = int(m[1]), _MONTHS.index(m[2].lower()) + 1, int(m[3])
    elif m := _DATE_ISO.match(text):
        y, mo, d = int(m[1]), int(m[2]), int(m[3])
        t = m[4] and (int(m[4]), int(m[5]), int(m[6] or 0))
    else:
        return None
    if not (1 <= mo <= 12 and 1 <= d <= 31):
        return None
    out = f"{y:04d}-{mo:02d}-{d:02d}"
    if t and any(t):
        out += f" {t[0]:02d}:{t[1]:02d}:{t[2]:02d}"
    return out


# ------------------------------------------------------------------ relations
@dataclass
class Attr:
    name: str                  # attribute name in RA
    col: str                   # column name in the SQL of the relation (unique within it)
    quals: frozenset[str]      # lower-case relation / variable names that may qualify it (PAT.PID)
    type: str = ""             # SQL type; DATE columns get the date constants converted


@dataclass
class Rel:
    """A translated relational expression, in one of three forms:

    named  – a table or a step (CTE): stands in FROM directly,
    query  – SELECT DISTINCT <exprs> FROM <from_> [WHERE <where>]: a selection or projection on top is
             merged into it (exprs[i] = (expression, qualified expression) of attrs[i] in that FROM),
    text   – any other SQL (set operations …), used as a derived table when something follows."""
    attrs: list[Attr]
    named: str | None = None
    from_: str | None = None
    where: str | None = None
    exprs: list[tuple[str, str]] = field(default_factory=list)
    star: bool = False                 # the select list is exactly '*'
    used: frozenset[str] = frozenset()
    sql_text: str | None = None
    setop: bool = False

    def select_list(self) -> list[str] | None:
        if self.star:
            return None
        out = []
        for a, (expr, _) in zip(self.attrs, self.exprs):
            natural = expr.rsplit(".", 1)[-1].strip('"')
            out.append(expr if natural == a.col else f"{expr} AS {q(a.col)}")
        return out

    def sql(self) -> str:
        if self.named:
            return _select(None, q(self.named), None)
        if self.sql_text is not None:
            return self.sql_text
        return _select(self.select_list(), self.from_, self.where)

    def names(self) -> list[str]:
        return [a.name for a in self.attrs]


class Scope:
    """Aliases used in one SELECT and its correlated subqueries. Derived tables are numbered t1, t2 …
    across the whole statement (counter shared by the translator), so nested queries are easy to read."""

    def __init__(self, counter: list[int], used: frozenset[str] = frozenset()):
        self.counter = counter
        self.used = set(used)

    def alias(self, base: str | None) -> str:
        if base is None:
            while True:
                self.counter[0] += 1
                name = f"t{self.counter[0]}"
                if name not in self.used:
                    break
        else:
            name, i = base, 2
            while name in self.used:
                name, i = f"{base}_{i}", i + 1
        self.used.add(name)
        return name


@dataclass
class Step:
    name: str                  # variable name as written
    ra: str                    # the whole line 'X := …'
    sql: str                   # standalone SQL that returns the step's relation
    columns: list[str] = field(default_factory=list)


@dataclass
class Translation:
    sql: str
    columns: list[str]
    steps: list[Step] = field(default_factory=list)


class Translator:
    def __init__(self, schema: Schema):
        self.schema = schema
        self.vars: dict[str, tuple[str, list[Attr]]] = {}     # lower name -> (CTE name, attributes)
        self.ctes: list[tuple[str, str]] = []
        self.counter = [0]                                       # derived tables t1, t2 …

    # -------------------------------------------------------------- sources
    def scope(self, used: frozenset[str] = frozenset()) -> Scope:
        return Scope(self.counter, used)

    def source(self, rel: Rel, scope: Scope) -> tuple[str, str]:
        """FROM item and its alias."""
        if rel.named:
            alias = scope.alias(rel.named)
            return (q(rel.named) if alias == rel.named else f"{q(rel.named)} AS {q(alias)}"), alias
        alias = scope.alias(None)
        return f"(\n{_indent(rel.sql())}\n) AS {alias}", alias

    def query(self, rel: Rel) -> Rel:
        """The relation as a query (SELECT … FROM … WHERE …) that more conditions or a projection can extend."""
        if rel.from_ is not None:
            return rel
        scope = self.scope()
        from_, alias = self.source(rel, scope)
        exprs = [(q(a.col), f"{q(alias)}.{q(a.col)}") for a in rel.attrs]
        return Rel(rel.attrs, from_=from_, exprs=exprs, star=True, used=frozenset(scope.used))

    # -------------------------------------------------------------- attributes
    @staticmethod
    def find(ref: AttrRef, attrs: list[Attr]) -> list[int]:
        name = ref.name.lower()
        hits = [i for i, a in enumerate(attrs) if a.name.lower() == name]
        if ref.qual:
            qual = ref.qual.lower()
            hits = [i for i in hits if qual in attrs[i].quals]
            if not hits:   # columns named 'pat.pid' after a product
                hits = [i for i, a in enumerate(attrs) if a.col.lower() == f"{qual}.{name}"]
        return hits

    def resolve(self, ref: AttrRef, sides: list[tuple[list[Attr], list[str]]]) -> tuple[str, Attr, int]:
        """(SQL expression, attribute, index of the side); sides = [(attributes, their SQL expressions)]."""
        found = [(attrs[i], exprs[i], k) for k, (attrs, exprs) in enumerate(sides) for i in self.find(ref, attrs)]
        if not found:
            available = ", ".join(dict.fromkeys(a.col if "." in a.col else a.name
                                                for attrs, _ in sides for a in attrs))
            raise RAError("ra.err.unknown_attr", ref.pos, name=ref.text(), available=available)
        if len(found) > 1:
            options = ", ".join(sorted({f"{sorted(a.quals)[0]}.{a.name}" if a.quals else a.name
                                        for a, _, _ in found}))
            raise RAError("ra.err.ambiguous_attr", ref.pos, name=ref.text(), options=options)
        attr, expr, side = found[0]
        return expr, attr, side

    # -------------------------------------------------------------- conditions
    def cond(self, node, sides) -> str:
        if isinstance(node, BoolOp):
            if node.op == "not":
                return f"NOT ({self.cond(node.args[0], sides)})"
            parts = []
            for arg in node.args:
                s = self.cond(arg, sides)
                if isinstance(arg, BoolOp) and arg.op != "not":
                    s = f"({s})"
                parts.append(s)
            return f" {node.op.upper()} ".join(parts)
        if isinstance(node, Cmp):
            left, lattr = self.value(node.left, sides)
            right, rattr = self.value(node.right, sides)
            left = self.date_const(node.left, rattr) or left
            right = self.date_const(node.right, lattr) or right
            return f"{left} {node.op} {right}"
        raise RAError("ra.err.expected_comparison", getattr(node, "pos", 0), got="?")

    @staticmethod
    def date_const(node, other: Attr | None) -> str | None:
        if isinstance(node, Const) and node.kind == "string" and other is not None \
                and re.search(r"DATE|TIME", other.type, re.I):
            iso = iso_date(node.value)
            if iso:
                return f"'{iso}'"
        return None

    def value(self, node, sides) -> tuple[str, Attr | None]:
        if isinstance(node, Const):
            if node.kind == "number":
                return node.value, None
            return "'" + node.value.replace("'", "''") + "'", None
        if isinstance(node, AttrRef):
            expr, attr, _ = self.resolve(node, sides)
            return expr, attr
        if isinstance(node, Arith):
            if node.op == "neg":
                inner, _ = self.value(node.left, sides)
                return f"-{inner}", None
            left, _ = self.value(node.left, sides)
            right, _ = self.value(node.right, sides)
            if isinstance(node.left, Arith) and node.left.op != "neg":
                left = f"({left})"
            if isinstance(node.right, Arith) and node.right.op != "neg":
                right = f"({right})"
            return f"{left} {node.op} {right}", None
        raise RAError("ra.err.expected", getattr(node, "pos", 0), what="hodnota / value", got="?")

    # -------------------------------------------------------------- relational operations
    def rel(self, node) -> Rel:
        if isinstance(node, Relation):
            return self.relation(node)
        if isinstance(node, Selection):
            return self.selection(node)
        if isinstance(node, Projection):
            return self.projection(node)
        if isinstance(node, Binary):
            left, right = self.rel(node.left), self.rel(node.right)
            if node.op == "natural":
                return self.join(left, right, natural=True)
            if node.op in ("lsemi", "lanti"):
                return self.semi(left, right, None, node.op == "lanti")
            if node.op in ("rsemi", "ranti"):
                return self.semi(right, left, None, node.op == "ranti")
            if node.op in ("ltheta_semi", "ltheta_anti"):
                return self.semi(left, right, node.cond, node.op == "ltheta_anti")
            if node.op in ("rtheta_semi", "rtheta_anti"):
                return self.semi(right, left, node.cond, node.op == "rtheta_anti")
            if node.op in ("product", "theta"):
                return self.join(left, right, cond=node.cond)
            if node.op in SET_SQL:
                return self.setop(left, right, node)
            if node.op == "divide":
                return self.divide(left, right, node)
        raise RAError("ra.err.unexpected", getattr(node, "pos", 0), token="?")

    def relation(self, node: Relation) -> Rel:
        key = node.name.lower()
        if key in self.vars:
            cte, attrs = self.vars[key]
            return Rel([Attr(a.name, a.col, a.quals | {key}, a.type) for a in attrs], named=cte)
        if key in self.schema:
            name, cols = self.schema[key]
            return Rel([Attr(c, c, frozenset({key}), t) for c, t in cols], named=name)
        available = ", ".join(sorted([n for n, _ in self.schema.values()] + [v for v in self.vars]))
        raise RAError("ra.err.unknown_relation", node.pos, name=node.name, available=available)

    def selection(self, node: Selection) -> Rel:
        r = self.query(self.rel(node.child))
        cond = self.cond(node.cond, [(r.attrs, [e for e, _ in r.exprs])])
        return replace(r, where=_and(r.where, cond))

    def projection(self, node: Projection) -> Rel:
        r = self.query(self.rel(node.child))
        attrs, exprs, seen = [], [], set()
        for item in node.items:
            _, attr, _ = self.resolve(item.attr, [(r.attrs, [e for e, _ in r.exprs])])
            i = next(k for k, a in enumerate(r.attrs) if a is attr)
            new = Attr(item.alias, item.alias, attr.quals, attr.type) if item.alias else attr
            if new.col.lower() in seen:
                raise RAError("ra.err.duplicate_attr", item.attr.pos, name=new.name)
            seen.add(new.col.lower())
            attrs.append(new)
            exprs.append(r.exprs[i])
        star = r.star and [a.col for a in attrs] == [a.col for a in r.attrs]
        return replace(r, attrs=attrs, exprs=exprs, star=star)

    @staticmethod
    def _label(rel: Rel, alias: str) -> str:
        """Name used for an attribute that both operands of a product have (PAT.PID, VIS.PID)."""
        if rel.named:
            return rel.named
        common = frozenset.intersection(*[a.quals for a in rel.attrs]) if rel.attrs else frozenset()
        return sorted(common)[0] if len(common) == 1 else alias

    def join(self, left: Rel, right: Rel, *, natural: bool = False, cond=None) -> Rel:
        """Natural join, Θ-join (cond) or Cartesian product (neither)."""
        scope = self.scope()
        lf, la = self.source(left, scope)
        rf, ra = self.source(right, scope)
        lcols = {a.col.lower() for a in left.attrs}
        rcols = {a.col.lower() for a in right.attrs}
        both = lcols & rcols
        attrs: list[Attr] = []
        exprs: list[tuple[str, str]] = []

        def ref(alias: str, col: str) -> tuple[str, str]:
            qual = f"{q(alias)}.{q(col)}"
            return (qual if col.lower() in both else q(col)), qual

        if natural:
            rmap = {a.name.lower(): a for a in right.attrs}
            common = [(a, rmap[a.name.lower()]) for a in left.attrs if a.name.lower() in rmap]
            use_natural = bool(common) and all(a.col == b.col for a, b in common) \
                and both == {a.col.lower() for a, _ in common}
            partner = {id(a): b for a, b in common}
            for a in left.attrs:
                b = partner.get(id(a))
                attrs.append(Attr(a.name, a.col, a.quals | (b.quals if b else frozenset()), a.type))
                e = ref(la, a.col)
                exprs.append((q(a.col), e[1]) if b is not None and use_natural else e)
            taken = {a.col.lower() for a in attrs}
            for b in right.attrs:
                if any(b is y for _, y in common):
                    continue
                col = b.col if b.col.lower() not in taken else f"{b.col}_2"
                taken.add(col.lower())
                attrs.append(Attr(b.name, col, b.quals, b.type))
                exprs.append(ref(ra, b.col))
            if use_natural:
                from_ = f"{lf}\n  NATURAL JOIN {rf}"
            elif common:
                on = " AND ".join(f"{q(la)}.{q(a.col)} = {q(ra)}.{q(b.col)}" for a, b in common)
                from_ = f"{lf}\n  JOIN {rf} ON {on}"
            else:
                from_ = f"{lf}\n  CROSS JOIN {rf}"
        else:
            clash = {a.name.lower() for a in left.attrs} & {a.name.lower() for a in right.attrs}
            taken: set[str] = set()
            for rel, alias in ((left, la), (right, ra)):
                label = self._label(rel, alias)
                for a in rel.attrs:
                    col = f"{label}.{a.name}" if a.name.lower() in clash else a.col
                    base, i = col, 2
                    while col.lower() in taken:
                        col, i = f"{base}_{i}", i + 1
                    taken.add(col.lower())
                    attrs.append(Attr(a.name, col, a.quals, a.type))
                    exprs.append(ref(alias, a.col))
            if cond is None:
                from_ = f"{lf}\n  CROSS JOIN {rf}"
            else:
                on = self.cond(cond, [(left.attrs, [f"{q(la)}.{q(a.col)}" for a in left.attrs]),
                                      (right.attrs, [f"{q(ra)}.{q(a.col)}" for a in right.attrs])])
                from_ = f"{lf}\n  JOIN {rf} ON {on}"
        return Rel(attrs, from_=from_, exprs=exprs, used=frozenset(scope.used))

    def semi(self, keep: Rel, other: Rel, cond, anti: bool) -> Rel:
        """Rows of `keep` that have (anti: that do not have) a partner in `other`."""
        k = self.query(keep)
        scope = self.scope(k.used)
        of, oa = self.source(other, scope)
        if cond is None:
            omap = {a.name.lower(): a for a in other.attrs}
            pairs = [(qe, omap[a.name.lower()]) for a, (_, qe) in zip(k.attrs, k.exprs) if a.name.lower() in omap]
            inner = " AND ".join(f"{q(oa)}.{q(b.col)} = {qe}" for qe, b in pairs) or None
        else:
            inner = self.cond(cond, [(k.attrs, [qe for _, qe in k.exprs]),
                                     (other.attrs, [f"{q(oa)}.{q(a.col)}" for a in other.attrs])])
        sub = f"SELECT 1\nFROM {of}" + (f"\nWHERE {inner}" if inner else "")
        exists = f"{'NOT ' if anti else ''}EXISTS (\n{_indent(sub)}\n)"
        return replace(k, where=_and(k.where, exists), used=frozenset(scope.used))

    def check_compatible(self, left: Rel, right: Rel, node) -> list[Attr]:
        """Attributes of `right` in the order of `left` (set operations need the same attributes)."""
        lnames = [a.name.lower() for a in left.attrs]
        rmap = {a.name.lower(): a for a in right.attrs}
        if len(left.attrs) != len(right.attrs) or set(lnames) != set(rmap) or len(set(lnames)) != len(lnames):
            raise RAError("ra.err.incompatible", node.pos, op=OP_SYMBOL.get(node.op, node.op),
                          left=", ".join(left.names()), right=", ".join(right.names()))
        return [rmap[n] for n in lnames]

    def member(self, rel: Rel, order: list[Attr] | None = None) -> str:
        """A SELECT that can be an operand of UNION / INTERSECT / EXCEPT."""
        if order is not None and [a.col for a in order] == [a.col for a in rel.attrs]:
            order = None
        if not rel.setop and order is None:
            return rel.sql()
        if order is not None and rel.from_ is not None:
            idx = {id(a): i for i, a in enumerate(rel.attrs)}
            reordered = [rel.attrs[idx[id(a)]] for a in order]
            ex = [rel.exprs[idx[id(a)]] for a in order]
            return replace(rel, attrs=reordered, exprs=ex, star=False).sql()
        scope = self.scope()
        from_, _ = self.source(rel, scope)
        return _select([q(a.col) for a in order] if order else None, from_, None)

    def setop(self, left: Rel, right: Rel, node: Binary) -> Rel:
        order = self.check_compatible(left, right, node)
        sql = f"{self.member(left)}\n{SET_SQL[node.op]}\n{self.member(right, order)}"
        attrs = [Attr(a.name, a.col, a.quals | b.quals, a.type) for a, b in zip(left.attrs, order)]
        return Rel(attrs, sql_text=sql, setop=True)

    def divide(self, left: Rel, right: Rel, node: Binary) -> Rel:
        lmap = {a.name.lower(): a for a in left.attrs}
        missing = [b.name for b in right.attrs if b.name.lower() not in lmap]
        if missing:
            raise RAError("ra.err.division_schema", node.pos, left=", ".join(left.names()),
                          right=", ".join(right.names()), missing=", ".join(missing))
        rset = {b.name.lower() for b in right.attrs}
        keep = [a for a in left.attrs if a.name.lower() not in rset]
        if not keep:
            raise RAError("ra.err.division_empty", node.pos, left=", ".join(left.names()))
        scope = self.scope()
        lf, la = self.source(left, scope)
        rf, ra = self.source(right, scope)
        lf2, la2 = self.source(left, scope)
        inner = " AND ".join([f"{q(la2)}.{q(a.col)} = {q(la)}.{q(a.col)}" for a in keep]
                             + [f"{q(la2)}.{q(lmap[b.name.lower()].col)} = {q(ra)}.{q(b.col)}"
                                for b in right.attrs])
        level2 = f"SELECT 1\nFROM {lf2}\nWHERE {inner}"
        level1 = f"SELECT 1\nFROM {rf}\nWHERE NOT EXISTS (\n{_indent(level2)}\n)"
        where = f"NOT EXISTS (\n{_indent(level1)}\n)"
        return Rel(keep, from_=lf, where=where, exprs=[(q(a.col), f"{q(la)}.{q(a.col)}") for a in keep],
                   used=frozenset(scope.used))

    # -------------------------------------------------------------- steps
    def cte_name(self, var: str) -> str:
        base = var.lower()
        taken = {n for n, _ in self.ctes} | set(self.schema)
        name, i = base, 2
        while name in taken:
            name, i = f"{base}_{i}", i + 1
        return name

    def with_prefix(self) -> str:
        if not self.ctes:
            return ""
        parts = [f"{q(name)} AS (\n{_indent(sql)}\n)" for name, sql in self.ctes]
        return "WITH " + ",\n".join(parts) + "\n"

    def subset(self, left: Rel, right: Rel, op: str, node) -> Rel:
        fake = Binary("except", None, None, None, getattr(node, "pos", 0), 0)
        order = self.check_compatible(left, right, fake)
        l_minus_r = f"{self.member(left)}\nEXCEPT\n{self.member(right, order)}"
        test = f"NOT EXISTS (\n{_indent(l_minus_r)}\n)"
        if op == "⊂":
            back = [next(a for a in left.attrs if a.name.lower() == b.name.lower()) for b in right.attrs]
            r_minus_l = f"{self.member(right)}\nEXCEPT\n{self.member(left, back)}"
            test += f"\nAND EXISTS (\n{_indent(r_minus_l)}\n)"
        sql = f"SELECT CASE WHEN {test}\nTHEN 'TRUE' ELSE 'FALSE' END AS result"
        return Rel([Attr("result", "result", frozenset())], sql_text=sql)


def schema_from_tables(tables) -> Schema:
    """Schema for the translator from Engine.tables() (TableInfo list)."""
    return {t.name.lower(): (t.name, [(c.name, c.type or "") for c in t.columns]) for t in tables}


def translate(src: str, schema: Schema) -> Translation:
    prog: Program = parse(src)
    tr = Translator(schema)
    steps: list[Step] = []
    last = None
    for a in prog.assignments:
        rel = tr.rel(a.expr)
        cte = tr.cte_name(a.name)
        tr.ctes.append((cte, rel.sql()))
        tr.vars[a.name.lower()] = (cte, [Attr(x.name, x.col, x.quals, x.type) for x in rel.attrs])
        last = (cte, rel)
        steps.append(Step(a.name, src[a.pos:a.end].strip(), tr.with_prefix() + _select(None, q(cte), None),
                          [x.col for x in rel.attrs]))
    if prog.result is None:
        cte, rel = last
        return Translation(tr.with_prefix() + _select(None, q(cte), None), [x.col for x in rel.attrs], steps)
    rel = tr.rel(prog.result)
    if prog.subset is not None:
        op, right_node = prog.subset
        rel = tr.subset(rel, tr.rel(right_node), op, right_node)
    return Translation(tr.with_prefix() + rel.sql(), [x.col for x in rel.attrs], steps)


def translate_with(src: str, tables_fn: Callable[[], list]) -> Translation:
    return translate(src, schema_from_tables(tables_fn()))
