"""Translation of a SQL query to relational algebra (notation of the RA Query editor) – the way back
to translate.py.

Only the part of SQL that relational algebra can express is translated:

    [WITH x AS (…), …]
    SELECT [DISTINCT] columns [AS alias] | * | t.*
    FROM table [alias] | (subquery) alias, … [[INNER] JOIN … ON … | NATURAL JOIN … | CROSS JOIN … | JOIN … USING (…)]
    [WHERE condition]          -- comparisons, AND / OR / NOT, BETWEEN, IN (list),
                               -- [NOT] EXISTS (…), [NOT] IN (SELECT …)  ->  semijoin / antijoin
    [UNION | INTERSECT | EXCEPT …]
    [ORDER BY …]               -- ignored with a note (a relation has no order)

Everything else (GROUP BY, aggregates, outer joins, NULL tests, LIKE, expressions in SELECT …) has no
counterpart in relational algebra; the error says which construct it is.

Mapping: comma = product ×, JOIN … ON = Θ-join [cond], NATURAL JOIN = *, WHERE = selection ( ),
the SELECT list = projection [ ] with renaming a->b, EXISTS / IN = Θ-semijoin <cond], NOT EXISTS /
NOT IN = Θ-antijoin !<cond], UNION / INTERSECT / EXCEPT = ∪ ∩ \\, WITH and subqueries in FROM =
steps X := …. A condition of WHERE that links the tables of a comma list becomes the Θ-join condition.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .translate import Schema, iso_date


class SqlToRaError(Exception):
    """key: i18n key (sql2ra.err.*), params: values for the message."""

    def __init__(self, key: str, **params):
        super().__init__(key)
        self.key = key
        self.params = params

    def message(self, t) -> str:
        return t(self.key, **self.params)

    def __str__(self) -> str:
        return f"{self.key} {self.params}"


@dataclass
class Conversion:
    ra: str
    notes: list[str] = field(default_factory=list)      # i18n keys of remarks (ORDER BY ignored …)


# ------------------------------------------------------------------ tokens
@dataclass
class Tok:
    kind: str           # word | qname | number | string | op | eof
    value: str
    pos: int

    @property
    def up(self) -> str:
        return self.value.upper() if self.kind == "word" else ""


_OPS = ["<>", "!=", "<=", ">=", "||", "::", "=", "<", ">", "(", ")", ",", ".", "*", "+", "-", "/", ";", "%"]
_WORD = re.compile(r"[^\W\d]\w*", re.UNICODE)
_NUM = re.compile(r"\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def tokenize(sql: str) -> list[Tok]:
    out: list[Tok] = []
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        if ch.isspace():
            i += 1
        elif sql.startswith("--", i):
            j = sql.find("\n", i)
            i = n if j < 0 else j
        elif sql.startswith("/*", i):
            j = sql.find("*/", i + 2)
            i = n if j < 0 else j + 2
        elif ch == "'":
            j, buf = i + 1, []
            while True:
                if j >= n:
                    raise SqlToRaError("sql2ra.err.unterminated_string")
                if sql[j] == "'":
                    if j + 1 < n and sql[j + 1] == "'":
                        buf.append("'")
                        j += 2
                        continue
                    break
                buf.append(sql[j])
                j += 1
            out.append(Tok("string", "".join(buf), i))
            i = j + 1
        elif ch == '"':
            j = sql.find('"', i + 1)
            if j < 0:
                raise SqlToRaError("sql2ra.err.unterminated_string")
            out.append(Tok("qname", sql[i + 1:j], i))
            i = j + 1
        elif m := _NUM.match(sql, i):
            out.append(Tok("number", m.group(0), i))
            i = m.end()
        elif m := _WORD.match(sql, i):
            out.append(Tok("word", m.group(0), i))
            i = m.end()
        else:
            for op in _OPS:
                if sql.startswith(op, i):
                    out.append(Tok("op", op, i))
                    i += len(op)
                    break
            else:
                raise SqlToRaError("sql2ra.err.bad_char", char=ch)
    out.append(Tok("eof", "", n))
    return out


# ------------------------------------------------------------------ AST
@dataclass
class Col:
    qual: str | None
    name: str


@dataclass
class Const:
    kind: str           # number | string
    value: str


@dataclass
class Arith:
    op: str             # + - * / neg
    left: object
    right: object = None


@dataclass
class Cmp:
    op: str
    left: object
    right: object


@dataclass
class BoolOp:
    op: str             # and | or | not
    args: list


@dataclass
class Exists:
    query: "Query"
    negated: bool = False


@dataclass
class InSub:
    expr: object
    query: "Query"
    negated: bool = False


@dataclass
class TableRef:
    name: str
    alias: str | None


@dataclass
class SubRef:
    query: "Query"
    alias: str


@dataclass
class Join:
    kind: str           # inner | natural | cross | using
    left: object
    right: object
    on: object = None
    using: list[str] = field(default_factory=list)


@dataclass
class SelItem:
    expr: object        # Col, or "*" / ("*", qual)
    alias: str | None = None


@dataclass
class Select:
    items: list[SelItem]
    from_: list         # comma separated from items (TableRef / SubRef / Join)
    where: object = None
    distinct: bool = False


@dataclass
class SetOp:
    op: str             # union | intersect | except
    left: object
    right: object


@dataclass
class Query:
    body: object        # Select | SetOp
    ctes: list[tuple[str, "Query"]] = field(default_factory=list)
    order_by: bool = False


# ------------------------------------------------------------------ parser
UNSUPPORTED_WORDS = {
    "GROUP": "GROUP BY", "HAVING": "HAVING", "LIMIT": "LIMIT", "OFFSET": "OFFSET", "FETCH": "FETCH FIRST",
    "LEFT": "LEFT JOIN", "RIGHT": "RIGHT JOIN", "FULL": "FULL JOIN", "WINDOW": "WINDOW",
}
STATEMENTS = {"INSERT", "UPDATE", "DELETE", "CREATE", "DROP", "ALTER", "GRANT", "REVOKE", "COMMIT", "ROLLBACK",
              "BEGIN", "MERGE", "TRUNCATE", "SAVEPOINT", "START", "SET"}
AGGREGATES = {"COUNT", "SUM", "AVG", "MIN", "MAX"}
CLAUSE_WORDS = {"FROM", "WHERE", "GROUP", "HAVING", "ORDER", "UNION", "INTERSECT", "EXCEPT", "MINUS", "LIMIT",
                "OFFSET", "FETCH", "JOIN", "INNER", "LEFT", "RIGHT", "FULL", "CROSS", "NATURAL", "ON", "USING",
                "AS", "AND", "OR", "NOT", "WINDOW", "SELECT", "WITH"}


class Parser:
    def __init__(self, sql: str):
        self.toks = tokenize(sql)
        self.i = 0

    @property
    def tok(self) -> Tok:
        return self.toks[self.i]

    def peek(self, k: int = 1) -> Tok:
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def take(self) -> Tok:
        t = self.tok
        self.i += 1
        return t

    def word(self, *words: str) -> bool:
        return self.tok.up in words

    def op(self, *ops: str) -> bool:
        return self.tok.kind == "op" and self.tok.value in ops

    def expect_word(self, w: str) -> None:
        if not self.word(w):
            raise self.expected(w)
        self.take()

    def expect_op(self, o: str) -> None:
        if not self.op(o):
            raise self.expected(f"'{o}'")
        self.take()

    def expected(self, what: str) -> SqlToRaError:
        t = self.tok
        return SqlToRaError("sql2ra.err.expected", what=what, got=t.value or "konec / end")

    def unsupported(self, feature: str) -> SqlToRaError:
        return SqlToRaError("sql2ra.err.unsupported", feature=feature)

    def name(self) -> str:
        t = self.tok
        if t.kind == "qname" or (t.kind == "word" and t.up not in CLAUSE_WORDS):
            self.take()
            return t.value
        raise self.expected("název / name")

    # -------------------------------------------------------------- statements
    def parse(self) -> Query:
        if self.tok.kind == "eof":
            raise SqlToRaError("sql2ra.err.empty")
        q = self.query()
        while self.op(";"):
            self.take()
        if self.tok.kind != "eof":
            if self.tok.up in STATEMENTS or self.tok.up == "SELECT":
                raise SqlToRaError("sql2ra.err.one_statement")
            raise SqlToRaError("sql2ra.err.unexpected", token=self.tok.value)
        return q

    def query(self) -> Query:
        if self.tok.up in STATEMENTS:
            raise SqlToRaError("sql2ra.err.not_select", statement=self.tok.up)
        ctes = []
        if self.word("WITH"):
            self.take()
            if self.word("RECURSIVE"):
                raise self.unsupported("WITH RECURSIVE")
            while True:
                cname = self.name()
                if self.op("("):
                    raise self.unsupported("WITH x(sloupce) / WITH x(columns)")
                self.expect_word("AS")
                self.expect_op("(")
                ctes.append((cname, self.query()))
                self.expect_op(")")
                if not self.op(","):
                    break
                self.take()
        body = self.set_expr()
        order = False
        if self.word("ORDER"):
            self.take()
            self.expect_word("BY")
            order = True
            depth = 0
            while self.tok.kind != "eof" and not (depth == 0 and (self.op(")", ";") or self.word("LIMIT", "OFFSET", "FETCH"))):
                if self.op("("):
                    depth += 1
                elif self.op(")"):
                    depth -= 1
                self.take()
        if self.word("LIMIT", "OFFSET", "FETCH"):
            raise self.unsupported(UNSUPPORTED_WORDS[self.tok.up])
        return Query(body, ctes, order)

    def set_expr(self):
        left = self.set_term()
        while self.word("UNION", "EXCEPT", "MINUS"):
            op = "except" if self.tok.up in ("EXCEPT", "MINUS") else "union"
            self.take()
            self._no_all(op)
            left = SetOp(op, left, self.set_term())
        return left

    def set_term(self):
        left = self.set_primary()
        while self.word("INTERSECT"):
            self.take()
            self._no_all("intersect")
            left = SetOp("intersect", left, self.set_primary())
        return left

    def _no_all(self, op: str) -> None:
        if self.word("ALL"):
            raise self.unsupported(f"{op.upper()} ALL")
        if self.word("DISTINCT"):
            self.take()

    def set_primary(self):
        if self.op("("):
            self.take()
            inner = self.query()
            self.expect_op(")")
            if inner.ctes or inner.order_by:
                raise self.unsupported("WITH / ORDER BY uvnitř závorek / inside parentheses")
            return inner.body
        return self.select()

    def select(self) -> Select:
        if not self.word("SELECT"):
            if self.tok.up in STATEMENTS:
                raise SqlToRaError("sql2ra.err.not_select", statement=self.tok.up)
            raise self.expected("SELECT")
        self.take()
        distinct = False
        if self.word("DISTINCT"):
            self.take()
            distinct = True
            if self.word("ON"):
                raise self.unsupported("DISTINCT ON")
        elif self.word("ALL"):
            self.take()
        items = [self.sel_item()]
        while self.op(","):
            self.take()
            items.append(self.sel_item())
        if not self.word("FROM"):
            raise SqlToRaError("sql2ra.err.no_from")
        self.take()
        from_ = [self.from_item()]
        while self.op(","):
            self.take()
            from_.append(self.from_item())
        where = None
        if self.word("WHERE"):
            self.take()
            where = self.cond()
        if self.word("GROUP", "HAVING", "WINDOW"):
            raise self.unsupported(UNSUPPORTED_WORDS[self.tok.up])
        return Select(items, from_, where, distinct)

    def sel_item(self) -> SelItem:
        if self.op("*"):
            self.take()
            return SelItem("*")
        if self.tok.kind in ("word", "qname") and self.peek().kind == "op" and self.peek().value == "." \
                and self.peek(2).kind == "op" and self.peek(2).value == "*":
            qual = self.take().value
            self.take()
            self.take()
            return SelItem(("*", qual))
        expr = self.value()
        if isinstance(expr, Const):                 # SELECT 1 … in EXISTS (checked in projection())
            return SelItem(expr)
        if not isinstance(expr, Col):
            raise self.unsupported("výraz v SELECT (RA umí jen vybrat sloupce) / an expression in SELECT")
        alias = None
        if self.word("AS"):
            self.take()
            alias = self.name()
        elif self.tok.kind == "qname" or (self.tok.kind == "word" and self.tok.up not in CLAUSE_WORDS):
            alias = self.name()
        return SelItem(expr, alias)

    # -------------------------------------------------------------- FROM
    def from_item(self):
        left = self.from_primary()
        while True:
            if self.word("LEFT", "RIGHT", "FULL"):
                raise self.unsupported(UNSUPPORTED_WORDS[self.tok.up])
            if self.word("NATURAL"):
                self.take()
                if self.word("LEFT", "RIGHT", "FULL"):
                    raise self.unsupported("NATURAL " + UNSUPPORTED_WORDS[self.tok.up])
                if self.word("INNER"):
                    self.take()
                self.expect_word("JOIN")
                left = Join("natural", left, self.from_primary())
            elif self.word("CROSS"):
                self.take()
                self.expect_word("JOIN")
                left = Join("cross", left, self.from_primary())
            elif self.word("JOIN", "INNER"):
                if self.word("INNER"):
                    self.take()
                self.expect_word("JOIN")
                right = self.from_primary()
                if self.word("USING"):
                    self.take()
                    self.expect_op("(")
                    cols = [self.name()]
                    while self.op(","):
                        self.take()
                        cols.append(self.name())
                    self.expect_op(")")
                    left = Join("using", left, right, using=cols)
                else:
                    self.expect_word("ON")
                    left = Join("inner", left, right, on=self.cond())
            else:
                return left

    def from_primary(self):
        if self.op("("):
            self.take()
            if self.word("SELECT", "WITH"):
                q = self.query()
                self.expect_op(")")
                if self.word("AS"):
                    self.take()
                if not (self.tok.kind == "qname" or (self.tok.kind == "word" and self.tok.up not in CLAUSE_WORDS)):
                    raise SqlToRaError("sql2ra.err.subquery_alias")
                return SubRef(q, self.name())
            inner = self.from_item()
            self.expect_op(")")
            return inner
        table = self.name()
        if self.op("."):                        # schema.table
            self.take()
            table = self.name()
        if self.op("("):
            raise self.unsupported("funkce v FROM / a function in FROM")
        alias = None
        if self.word("AS"):
            self.take()
            alias = self.name()
        elif self.tok.kind == "qname" or (self.tok.kind == "word" and self.tok.up not in CLAUSE_WORDS):
            alias = self.name()
        return TableRef(table, alias)

    # -------------------------------------------------------------- conditions
    def cond(self):
        args = [self.cond_and()]
        while self.word("OR"):
            self.take()
            args.append(self.cond_and())
        return args[0] if len(args) == 1 else BoolOp("or", args)

    def cond_and(self):
        args = [self.cond_not()]
        while self.word("AND"):
            self.take()
            args.append(self.cond_not())
        return args[0] if len(args) == 1 else BoolOp("and", args)

    def cond_not(self):
        if self.word("NOT"):
            self.take()
            inner = self.cond_not()
            if isinstance(inner, Exists):
                return Exists(inner.query, not inner.negated)
            if isinstance(inner, InSub):
                return InSub(inner.expr, inner.query, not inner.negated)
            return BoolOp("not", [inner])
        if self.word("EXISTS"):
            self.take()
            self.expect_op("(")
            q = self.query()
            self.expect_op(")")
            return Exists(q)
        if self.op("("):
            # '(' starts either a nested condition or an arithmetic expression: try the condition
            save = self.i
            self.take()
            if not self.word("SELECT", "WITH"):
                try:
                    c = self.cond()
                    if self.op(")") and isinstance(c, (Cmp, BoolOp, Exists, InSub)):
                        self.take()
                        return c
                except SqlToRaError:
                    pass
            self.i = save
        return self.predicate()

    def predicate(self):
        left = self.value()
        negated = False
        if self.word("NOT"):
            self.take()
            negated = True
        if self.word("IS"):
            raise self.unsupported("IS [NOT] NULL (RA nezná NULL / RA has no NULL)")
        if self.word("LIKE", "ILIKE", "SIMILAR"):
            raise self.unsupported("LIKE")
        if self.word("BETWEEN"):
            self.take()
            lo = self.value()
            self.expect_word("AND")
            hi = self.value()
            c = BoolOp("and", [Cmp(">=", left, lo), Cmp("<=", left, hi)])
            return BoolOp("not", [c]) if negated else c
        if self.word("IN"):
            self.take()
            self.expect_op("(")
            if self.word("SELECT", "WITH"):
                q = self.query()
                self.expect_op(")")
                return InSub(left, q, negated)
            values = [self.value()]
            while self.op(","):
                self.take()
                values.append(self.value())
            self.expect_op(")")
            c = BoolOp("or", [Cmp("=", left, v) for v in values]) if len(values) > 1 else Cmp("=", left, values[0])
            return BoolOp("not", [c]) if negated else c
        if negated:
            raise self.expected("BETWEEN / IN")
        if self.op("=", "<>", "!=", "<", ">", "<=", ">="):
            op = self.take().value
            if self.word("ANY", "SOME", "ALL"):
                raise self.unsupported(f"{op} {self.tok.up} (…)")
            return Cmp("<>" if op == "!=" else op, left, self.value())
        raise self.expected("porovnání / a comparison")

    # -------------------------------------------------------------- values
    def value(self):
        left = self.term()
        while self.op("+", "-", "||"):
            if self.op("||"):
                raise self.unsupported("|| (spojování řetězců / string concatenation)")
            op = self.take().value
            left = Arith(op, left, self.term())
        return left

    def term(self):
        left = self.factor()
        while self.op("*", "/", "%"):
            if self.op("%"):
                raise self.unsupported("%")
            op = self.take().value
            left = Arith(op, left, self.factor())
        return left

    def factor(self):
        t = self.tok
        if self.op("-"):
            self.take()
            inner = self.factor()
            if isinstance(inner, Const) and inner.kind == "number":
                return Const("number", "-" + inner.value)
            return Arith("neg", inner)
        if self.op("("):
            self.take()
            if self.word("SELECT", "WITH"):
                raise self.unsupported("poddotaz jako hodnota / a scalar subquery")
            v = self.value()
            if self.op(","):
                raise self.unsupported("(a, b) – řádkový konstruktor / a row constructor")
            self.expect_op(")")
            return v
        if t.kind == "number":
            self.take()
            return Const("number", t.value)
        if t.kind == "string":
            self.take()
            return Const("string", t.value)
        if t.up in ("DATE", "TIMESTAMP") and self.peek().kind == "string":
            self.take()
            return Const("string", self.take().value)
        if t.up == "NULL":
            raise self.unsupported("NULL")
        if t.up == "CASE":
            raise self.unsupported("CASE")
        if t.up in ("TRUE", "FALSE"):
            raise self.unsupported(t.up)
        if t.kind in ("word", "qname"):
            if self.peek().kind == "op" and self.peek().value == "(":
                fn = t.value.upper()
                raise self.unsupported(f"agregační funkce / aggregate {fn}" if fn in AGGREGATES
                                       else f"funkce / function {fn}")
            name = self.name()
            if self.op("."):
                self.take()
                return Col(name, self.name())
            return Col(None, name)
        raise self.expected("hodnota / value")


# ------------------------------------------------------------------ generator
@dataclass
class Entry:
    """One relation in FROM: its RA name (table, alias variable or step) and columns."""
    ra: str
    sql_names: set[str]           # lower-case names SQL may qualify it with (alias, or table name)
    cols: list[str]
    hidden: set[str] = field(default_factory=set)   # lower columns merged by JOIN … USING (not in SELECT *)


@dataclass
class Expr:
    text: str
    atomic: bool                  # a name, possibly with selections / projections: needs no { }

    def wrapped(self) -> str:
        return self.text if self.atomic else "{" + self.text + "}"


class Generator:
    def __init__(self, schema: Schema):
        self.schema = schema
        self.steps: list[tuple[str, str]] = []
        self.step_cols: dict[str, list[str]] = {}      # lower step name -> columns
        self.cte_vars: dict[str, str] = {}             # lower CTE name -> RA variable
        self.taken: set[str] = set()                   # lower RA names in use (variables)
        self.table_uses: dict[str, int] = {}
        self.notes: list[str] = []

    # -------------------------------------------------------------- names
    def count_tables(self, node) -> None:
        if isinstance(node, Query):
            for _, q in node.ctes:
                self.count_tables(q)
            self.count_tables(node.body)
        elif isinstance(node, SetOp):
            self.count_tables(node.left)
            self.count_tables(node.right)
        elif isinstance(node, Select):
            for f in node.from_:
                self.count_tables(f)
            self.count_tables(node.where)
        elif isinstance(node, Join):
            self.count_tables(node.left)
            self.count_tables(node.right)
            self.count_tables(node.on)
        elif isinstance(node, TableRef):
            key = node.name.lower()
            self.table_uses[key] = self.table_uses.get(key, 0) + 1
        elif isinstance(node, SubRef):
            self.count_tables(node.query)
        elif isinstance(node, BoolOp):
            for a in node.args:
                self.count_tables(a)
        elif isinstance(node, (Exists, InSub)):
            self.count_tables(node.query)

    def fresh(self, base: str) -> str:
        name, i = base, 2
        while name.lower() in self.taken or name.lower() in self.schema:
            name, i = f"{base}{i}", i + 1
        self.taken.add(name.lower())
        return name

    def table_entry(self, ref: TableRef) -> Entry:
        key = ref.name.lower()
        if key in self.cte_vars:                                  # WITH x AS (…): a step
            real = self.cte_vars[key]
            cols = self.step_cols[real.lower()]
            self.taken.add(real.lower())
            return Entry(real, {(ref.alias or ref.name).lower()}, cols)
        elif key in self.schema:
            real, cols = self.schema[key][0], [c for c, _ in self.schema[key][1]]
        else:
            raise SqlToRaError("sql2ra.err.unknown_table", name=ref.name,
                               available=", ".join(sorted(n for n, _ in self.schema.values())))
        sql_names = {(ref.alias or ref.name).lower()}
        if ref.alias is None or self.table_uses.get(key, 0) <= 1:
            if ref.alias is None and key in self.taken:          # second use without an alias
                var = self.fresh(real)
                self.steps.append((var, real))
                self.step_cols[var.lower()] = cols
                return Entry(var, sql_names, cols)
            self.taken.add(key)
            return Entry(real, sql_names, cols)
        var = self.fresh(ref.alias)                               # self-join: a variable per alias
        self.steps.append((var, real))
        self.step_cols[var.lower()] = cols
        return Entry(var, sql_names, cols)

    # -------------------------------------------------------------- columns and conditions
    @staticmethod
    def find(col: Col, entries: list[Entry]) -> list[Entry]:
        name = col.name.lower()
        if col.qual:
            return [e for e in entries if col.qual.lower() in e.sql_names and name in (c.lower() for c in e.cols)]
        return [e for e in entries if name in (c.lower() for c in e.cols)]

    def owner(self, col: Col, scopes: list[list[Entry]]) -> tuple[Entry, int]:
        """The relation a column belongs to and the level of the scope (0 = the current SELECT)."""
        for level, entries in enumerate(scopes):
            hits = self.find(col, entries)
            if hits:
                return hits[0], level
        if col.qual and not any(col.qual.lower() in e.sql_names for s in scopes for e in s):
            raise SqlToRaError("sql2ra.err.unknown_qualifier", name=col.qual)
        raise SqlToRaError("sql2ra.err.unknown_column", name=f"{col.qual}.{col.name}" if col.qual else col.name)

    def col_text(self, col: Col, scopes: list[list[Entry]], visible: list[Entry]) -> str:
        entry, _ = self.owner(col, scopes)
        real = next(c for c in entry.cols if c.lower() == col.name.lower())
        shared = sum(1 for e in visible if real.lower() in (c.lower() for c in e.cols))
        return f"{entry.ra}.{real}" if shared > 1 else real

    def date_type(self, col: Col, scopes) -> bool:
        try:
            entry, _ = self.owner(col, scopes)
        except SqlToRaError:
            return False
        key = entry.ra.lower()
        table = self.schema.get(key)
        if table is None:
            src = next((s for n, s in self.steps if n.lower() == key), None)
            table = self.schema.get(src.lower()) if src else None
        if table is None:
            return False
        return any(c.lower() == col.name.lower() and re.search(r"DATE|TIME", t, re.I) for c, t in table[1])

    def value_text(self, v, scopes, visible, date: bool = False) -> str:
        if isinstance(v, Col):
            return self.col_text(v, scopes, visible)
        if isinstance(v, Const):
            if v.kind == "number":
                return v.value
            text = v.value
            if date and (iso := iso_date(text)) and len(iso) == 10:
                y, m, d = iso.split("-")
                text = f"{int(d)}.{int(m)}.{y}"                   # dates as written in the RA editor
            return "'" + text.replace("'", "''") + "'"
        if isinstance(v, Arith):
            if v.op == "neg":
                return "-" + self.value_text(v.left, scopes, visible)
            parts = []
            for side in (v.left, v.right):
                s = self.value_text(side, scopes, visible)
                parts.append(f"({s})" if isinstance(side, Arith) and side.op != "neg" else s)
            return f"{parts[0]} {v.op} {parts[1]}"
        raise SqlToRaError("sql2ra.err.unexpected", token="?")

    def cond_text(self, c, scopes, visible) -> str:
        if isinstance(c, BoolOp):
            if c.op == "not":
                return "¬(" + self.cond_text(c.args[0], scopes, visible) + ")"
            sym = " ∧ " if c.op == "and" else " ∨ "
            parts = []
            for a in c.args:
                s = self.cond_text(a, scopes, visible)
                parts.append(f"({s})" if isinstance(a, BoolOp) and a.op != "not" and a.op != c.op else s)
            return sym.join(parts)
        if isinstance(c, Cmp):
            ldate = isinstance(c.left, Col) and self.date_type(c.left, scopes)
            rdate = isinstance(c.right, Col) and self.date_type(c.right, scopes)
            left = self.value_text(c.left, scopes, visible, date=rdate)
            right = self.value_text(c.right, scopes, visible, date=ldate)
            return f"{left} {c.op} {right}"
        if isinstance(c, (Exists, InSub)):
            raise SqlToRaError("sql2ra.err.subquery_position")
        raise SqlToRaError("sql2ra.err.unexpected", token="?")

    def refs(self, node, scopes) -> list[tuple[Entry, int]]:
        """Relations (and their scope level) that a condition refers to."""
        out: list[tuple[Entry, int]] = []
        if isinstance(node, Col):
            out.append(self.owner(node, scopes))
        elif isinstance(node, (Cmp,)):
            out += self.refs(node.left, scopes) + self.refs(node.right, scopes)
        elif isinstance(node, Arith):
            out += self.refs(node.left, scopes)
            if node.right is not None:
                out += self.refs(node.right, scopes)
        elif isinstance(node, BoolOp):
            for a in node.args:
                out += self.refs(a, scopes)
        elif isinstance(node, (Exists, InSub)):
            raise SqlToRaError("sql2ra.err.subquery_position")
        return out

    @staticmethod
    def conjuncts(c) -> list:
        if c is None:
            return []
        if isinstance(c, BoolOp) and c.op == "and":
            return [x for a in c.args for x in Generator.conjuncts(a)]
        return [c]

    @staticmethod
    def and_all(parts: list):
        return parts[0] if len(parts) == 1 else BoolOp("and", parts)

    # -------------------------------------------------------------- FROM
    def from_tree(self, node, scopes_outer) -> tuple[Expr, list[Entry]]:
        if isinstance(node, TableRef):
            e = self.table_entry(node)
            return Expr(e.ra, True), [e]
        if isinstance(node, SubRef):
            ra, cols = self.query_ra(node.query, scopes_outer)
            var = self.fresh(node.alias)
            self.steps.append((var, ra.text))
            self.step_cols[var.lower()] = cols
            return Expr(var, True), [Entry(var, {node.alias.lower()}, cols)]
        if isinstance(node, Join):
            left, le = self.from_tree(node.left, scopes_outer)
            right, re_ = self.from_tree(node.right, scopes_outer)
            entries = le + re_
            if node.kind == "natural":
                return Expr(f"{left.text} * {right.wrapped()}", False), entries
            if node.kind == "cross":
                return Expr(f"{left.text} × {right.wrapped()}", False), entries
            if node.kind == "using":
                conds = []
                for c in node.using:
                    lo = self.find(Col(None, c), le)
                    ro = self.find(Col(None, c), re_)
                    if not lo or not ro:
                        raise SqlToRaError("sql2ra.err.unknown_column", name=c)
                    conds.append(f"{lo[0].ra}.{c} = {ro[0].ra}.{c}")
                    ro[0].hidden.add(c.lower())        # SELECT * shows a USING column once
                return Expr(f"{left.text} [{' ∧ '.join(conds)}] {right.wrapped()}", False), entries
            scopes = [entries] + scopes_outer
            for _, level in self.refs(node.on, scopes):
                if level > 0:
                    raise SqlToRaError("sql2ra.err.correlated_join")
            cond = self.cond_text(node.on, scopes, entries)
            return Expr(f"{left.text} [{cond}] {right.wrapped()}", False), entries
        raise SqlToRaError("sql2ra.err.unexpected", token="?")

    # -------------------------------------------------------------- SELECT
    def select_ra(self, sel: Select, outer: list[list[Entry]], *, keep_all: bool = False,
                  names: list[str] | None = None) -> tuple[Expr, list[str], list[Entry], list]:
        """(RA expression, output columns, entries, correlated conjuncts). keep_all: no projection
        (a subquery of EXISTS / IN keeps its attributes for the semijoin condition)."""
        parts = [self.from_tree(f, outer) for f in sel.from_]
        entries = [e for _, es in parts for e in es]
        scopes = [entries] + outer

        plain, semis, correlated = [], [], []
        for c in self.conjuncts(sel.where):
            if isinstance(c, (Exists, InSub)):
                semis.append(c)
                continue
            levels = {lvl for _, lvl in self.refs(c, scopes)}
            if levels - {0, 1}:
                raise SqlToRaError("sql2ra.err.too_deep")
            if 1 in levels:
                if not outer:
                    raise SqlToRaError("sql2ra.err.unknown_column", name="?")
                correlated.append(c)
            else:
                plain.append(c)

        # comma list: a condition that links the next relation with the previous ones becomes its Θ-condition
        expr, seen = parts[0][0], list(parts[0][1])
        for part, es in parts[1:]:
            ids = {id(e) for e in es}
            prev = {id(e) for e in seen}
            link = []
            for c in list(plain):
                rs = {id(e) for e, _ in self.refs(c, scopes)}
                if rs & ids and rs & prev and rs <= ids | prev:
                    link.append(c)
                    plain.remove(c)
            seen += es
            if link:
                cond = self.cond_text(self.and_all(link), scopes, seen)
                expr = Expr(f"{expr.text} [{cond}] {part.wrapped()}", False)
            else:
                expr = Expr(f"{expr.text} × {part.wrapped()}", False)

        if plain:
            expr = Expr(f"{expr.wrapped()}({self.cond_text(self.and_all(plain), scopes, entries)})", expr.atomic)

        for s in semis:
            expr = self.semijoin(expr, entries, s, scopes)

        if keep_all:
            return expr, [c for e in entries for c in e.cols], entries, correlated

        cols, items, star = self.projection(sel, entries, scopes, names)
        if not star:
            expr = Expr(f"{expr.wrapped()}[{', '.join(items)}]", expr.atomic)
        return expr, cols, entries, correlated

    def projection(self, sel: Select, entries: list[Entry], scopes,
                   names: list[str] | None = None) -> tuple[list[str], list[str], bool]:
        """names: the attribute names the result must have (the right side of a set operation gets the names of the left side)."""
        cols, items = [], []
        only_star = all(it.expr == "*" for it in sel.items) and len(sel.items) == 1             and not any(e.hidden for e in entries)
        for it in sel.items:
            if it.expr == "*" or isinstance(it.expr, tuple):
                chosen = entries if it.expr == "*" else \
                    [e for e in entries if it.expr[1].lower() in e.sql_names]
                if not chosen:
                    raise SqlToRaError("sql2ra.err.unknown_qualifier", name=it.expr[1])
                for e in chosen:
                    for c in e.cols:
                        if it.expr == "*" and c.lower() in e.hidden:
                            continue
                        items.append(self.col_text(Col(next(iter(e.sql_names)), c), [entries], entries))
                        cols.append(c)
                continue
            if isinstance(it.expr, Const):
                raise SqlToRaError("sql2ra.err.unsupported",
                                   feature="výraz v SELECT (RA umí jen vybrat sloupce) / an expression in SELECT")
            text = self.col_text(it.expr, scopes, entries)
            base = text.rsplit(".", 1)[-1]
            if it.alias and it.alias.lower() != base.lower():
                alias = it.alias if re.fullmatch(r"[^\W\d]\w*", it.alias) else '"' + it.alias + '"'
                items.append(f"{text}->{alias}")
                cols.append(it.alias)
            else:
                items.append(text)
                cols.append(base)
        if names is not None and len(names) == len(items) and [c.lower() for c in cols] != [n.lower() for n in names]:
            renamed = []
            for item, col, want in zip(items, cols, names):
                base = item.split("->")[0]
                renamed.append(base if base.rsplit(".", 1)[-1].lower() == want.lower() else f"{base}->{want}")
            items, cols, only_star = renamed, list(names), False
        if len({c.lower() for c in cols}) != len(cols) and not only_star:
            raise SqlToRaError("sql2ra.err.duplicate_columns", columns=", ".join(cols))
        return cols, items, only_star

    def semijoin(self, expr: Expr, entries: list[Entry], s, scopes) -> Expr:
        q = s.query
        if q.ctes or not isinstance(q.body, Select):
            raise SqlToRaError("sql2ra.err.subquery_setop")
        sub, _, sub_entries, correlated = self.select_ra(q.body, scopes, keep_all=True)
        inner_scopes = [sub_entries] + scopes
        visible = entries + sub_entries
        conds = []
        if isinstance(s, InSub):
            items = q.body.items
            if len(items) != 1 or items[0].expr == "*" or isinstance(items[0].expr, tuple):
                raise SqlToRaError("sql2ra.err.in_columns")
            left = self.value_text(s.expr, scopes, visible)
            right = self.col_text(items[0].expr, inner_scopes, visible)
            conds.append(f"{left} = {right}")
            if s.negated:
                self.note("sql2ra.note.not_in")
        for c in correlated:
            conds.append(self.cond_text(c, inner_scopes, visible))
        if not conds:
            raise SqlToRaError("sql2ra.err.uncorrelated")
        cond = " ∧ ".join(f"({c})" if " ∨ " in c else c for c in conds)
        op = "!<" if s.negated else "<"
        return Expr(f"{expr.text} {op}{cond}] {sub.wrapped()}", False)

    # -------------------------------------------------------------- queries
    def body_ra(self, node, outer, names: list[str] | None = None) -> tuple[Expr, list[str]]:
        if isinstance(node, Select):
            expr, cols, _, correlated = self.select_ra(node, outer, names=names)
            if correlated:
                raise SqlToRaError("sql2ra.err.correlated_from")
            return expr, cols
        left, lcols = self.body_ra(node.left, outer, names)
        right, rcols = self.body_ra(node.right, outer, lcols)
        if len(lcols) != len(rcols):
            raise SqlToRaError("sql2ra.err.setop_columns", left=len(lcols), right=len(rcols))
        if [c.lower() for c in lcols] != [c.lower() for c in rcols]:
            if len({c.lower() for c in rcols}) != len(rcols):
                raise SqlToRaError("sql2ra.err.duplicate_columns", columns=", ".join(rcols))
            renames = [r if r.lower() == lc.lower() else f"{r}->{lc}" for r, lc in zip(rcols, lcols)]
            right = Expr(f"{right.wrapped()}[{', '.join(renames)}]", right.atomic)
        sym = {"union": "∪", "intersect": "∩", "except": "\\"}[node.op]
        return Expr(f"{left.text} {sym} {right.wrapped()}", False), lcols

    def query_ra(self, q: Query, outer) -> tuple[Expr, list[str]]:
        for name, sub in q.ctes:
            ra, cols = self.query_ra(sub, outer)
            var = self.fresh(name)
            self.steps.append((var, ra.text))
            self.step_cols[var.lower()] = cols
            self.cte_vars[name.lower()] = var
        if q.order_by:
            self.note("sql2ra.note.order_by")
        return self.body_ra(q.body, outer)

    def note(self, key: str) -> None:
        if key not in self.notes:
            self.notes.append(key)


def convert(sql: str, schema: Schema) -> Conversion:
    """SQL query -> RA program (steps 'X := …' on their own lines, then the result). Raises SqlToRaError."""
    query = Parser(sql).parse()
    gen = Generator(schema)
    gen.count_tables(query)
    expr, _ = gen.query_ra(query, [])
    lines = [f"{name} := {text}" for name, text in gen.steps] + [expr.text]
    if not _has_distinct(query.body):
        gen.note("sql2ra.note.set")
    return Conversion("\n".join(lines), gen.notes)


def _has_distinct(node) -> bool:
    if isinstance(node, Select):
        return node.distinct
    return True                     # UNION / INTERSECT / EXCEPT remove duplicates as well
