"""Lexer and parser of relational algebra in the notation of the RA Query editor (DBS portal).

Grammar (all binary operations have the same priority and are evaluated from left to right;
selection ( ) and projection [ ] bind only to the operand right before them; { } groups):

    program    := (NAME ':=' expr)* [expr [('⊆' | '⊂') expr]]
    expr       := operand (binop operand)*
    operand    := (NAME | '{' expr '}') ('(' cond ')' | '[' items ']')*
    binop      := '*' | '<*' | '*>' | '!<*' | '!*>' | '×' | '∪' | '∩' | '\\' | '-' | '÷'
                | '[' cond ']' | '<' cond ']' | '[' cond '>' | '!<' cond ']' | '![' cond '>'
    items      := attr [('->' | '→') (NAME | "quoted name")] (',' ...)*
    cond       := and ('∨' and)*          and := not ('∧' not)*        not := '¬' not | '(' cond ')' | cmp
    cmp        := arith ('=' | '!=' | '<>' | '<' | '>' | '<=' | '>=') arith
    arith      := term (('+' | '-') term)*   term := factor (('*' | '/') factor)*
    factor     := number | 'string' | attr | '(' arith ')' | '-' factor        attr := NAME ['.' NAME]

The same characters mean different things in different places ('[' starts a projection or a Θ-join,
'>' compares or closes a right Θ-semijoin, '*' joins or multiplies), so the parser tries the
alternatives and backtracks.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .errors import RAError


# ------------------------------------------------------------------ tokens
@dataclass
class Token:
    kind: str          # name | number | string | qname | op | eof
    value: str
    pos: int
    end: int


# longest first; the toolbar of the editor has exactly these symbols (plus ASCII alternatives)
OPERATORS = [":=", "!<*", "!*>", "!<", "![", "<*", "*>", "->", "<=", ">=", "!=", "<>",
             "→", "≤", "≥", "≠", "=", "<", ">", "*", "×", "∪", "∩", "\\", "÷", "∧", "∨", "¬",
             "+", "-", "/", "(", ")", "[", "]", "{", "}", ",", ".", "⊆", "⊂"]
TYPOGRAPHIC_QUOTES = "‘’‚‛“”„‟´`"
_NAME = re.compile(r"[^\W\d]\w*", re.UNICODE)
_NUMBER = re.compile(r"\d+(?:\.\d+)?")


def tokenize(src: str) -> list[Token]:
    tokens: list[Token] = []
    i, n = 0, len(src)
    while i < n:
        ch = src[i]
        if ch.isspace():
            i += 1
            continue
        if ch == "'":
            j, buf = i + 1, []
            while True:
                if j >= n:
                    raise RAError("ra.err.unterminated_string", i)
                if src[j] == "'":
                    if j + 1 < n and src[j + 1] == "'":
                        buf.append("'")
                        j += 2
                        continue
                    break
                buf.append(src[j])
                j += 1
            tokens.append(Token("string", "".join(buf), i, j + 1))
            i = j + 1
            continue
        if ch == '"':
            j = src.find('"', i + 1)
            if j < 0:
                raise RAError("ra.err.unterminated_name", i)
            tokens.append(Token("qname", src[i + 1:j], i, j + 1))
            i = j + 1
            continue
        if ch in TYPOGRAPHIC_QUOTES:
            raise RAError("ra.err.typographic_quote", i, char=ch)
        m = _NUMBER.match(src, i)
        if m:
            tokens.append(Token("number", m.group(0), i, m.end()))
            i = m.end()
            continue
        m = _NAME.match(src, i)
        if m:
            tokens.append(Token("name", m.group(0), i, m.end()))
            i = m.end()
            continue
        for op in OPERATORS:
            if src.startswith(op, i):
                tokens.append(Token("op", op, i, i + len(op)))
                i += len(op)
                break
        else:
            raise RAError("ra.err.bad_char", i, char=ch)
    tokens.append(Token("eof", "", n, n))
    return tokens


# ------------------------------------------------------------------ AST: conditions
@dataclass
class AttrRef:
    qual: str | None
    name: str
    pos: int

    def text(self) -> str:
        return f"{self.qual}.{self.name}" if self.qual else self.name


@dataclass
class Const:
    value: str
    kind: str          # number | string
    pos: int


@dataclass
class Arith:
    op: str            # + - * / or 'neg'
    left: object
    right: object | None
    pos: int


@dataclass
class Cmp:
    op: str
    left: object
    right: object
    pos: int


@dataclass
class BoolOp:
    op: str            # and | or | not
    args: list
    pos: int


# ------------------------------------------------------------------ AST: relations
@dataclass
class Relation:
    name: str
    pos: int
    end: int


@dataclass
class Selection:
    child: object
    cond: object
    pos: int
    end: int


@dataclass
class ProjItem:
    attr: AttrRef
    alias: str | None


@dataclass
class Projection:
    child: object
    items: list[ProjItem]
    pos: int
    end: int


@dataclass
class Binary:
    op: str            # see BINARY_OPS values
    left: object
    right: object
    cond: object | None
    pos: int           # position of the operator
    end: int


@dataclass
class Assignment:
    name: str
    expr: object
    pos: int
    end: int


@dataclass
class Program:
    assignments: list[Assignment] = field(default_factory=list)
    result: object | None = None
    subset: tuple[str, object] | None = None     # ('⊆' | '⊂', right expression) of a top-level inclusion test


BINARY_OPS = {"*": "natural", "<*": "lsemi", "*>": "rsemi", "!<*": "lanti", "!*>": "ranti",
              "×": "product", "∪": "union", "∩": "intersect", "\\": "except", "-": "except", "÷": "divide"}
# Θ operations: opening token -> (closing token, operation)
THETA_OPS = {"[": {"]": "theta", ">": "rtheta_semi"}, "<": {"]": "ltheta_semi"},
             "!<": {"]": "ltheta_anti"}, "![": {">": "rtheta_anti"}}
CMP_OPS = {"=": "=", "!=": "<>", "<>": "<>", "≠": "<>", "<": "<", ">": ">", "<=": "<=", ">=": ">=",
           "≤": "<=", "≥": ">="}
RENAME = ("->", "→")
ARITH_OPS = {"+", "-", "*", "/"}


class _Fail(Exception):
    """Internal: an alternative did not match (the parser backtracks)."""


class Parser:
    def __init__(self, src: str):
        self.src = src
        self.toks = tokenize(src)
        self.i = 0

    # -------------------------------------------------------------- helpers
    @property
    def tok(self) -> Token:
        return self.toks[self.i]

    def peek(self, k: int = 1) -> Token:
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def is_op(self, *values: str) -> bool:
        return self.tok.kind == "op" and self.tok.value in values

    def take(self) -> Token:
        t = self.tok
        self.i = min(self.i + 1, len(self.toks) - 1)
        return t

    def expect(self, value: str, what: str | None = None) -> Token:
        if not self.is_op(value):
            raise self.error_expected(what or f"'{value}'")
        return self.take()

    def error_expected(self, what: str) -> RAError:
        t = self.tok
        got = "konec / end" if t.kind == "eof" else t.value if t.kind != "string" else f"'{t.value}'"
        return RAError("ra.err.expected", t.pos, what=what, got=got)

    def starts_operand(self) -> bool:
        return self.tok.kind == "name" or self.is_op("{")

    # -------------------------------------------------------------- program
    def parse_program(self) -> Program:
        prog = Program()
        if self.tok.kind == "eof":
            raise RAError("ra.err.empty", 0)
        while self.tok.kind == "name" and self.peek().kind == "op" and self.peek().value == ":=":
            name = self.take()
            self.take()
            if self.tok.kind == "eof":
                raise self.error_expected("výraz / expression")
            expr = self.parse_expr()
            prog.assignments.append(Assignment(name.value, expr, name.pos, self.toks[self.i - 1].end))
        if self.tok.kind != "eof":
            prog.result = self.parse_expr()
            if self.is_op("⊆", "⊂"):
                op = self.take().value
                prog.subset = (op, self.parse_expr())
        if self.tok.kind != "eof":
            t = self.tok
            if t.kind == "op" and t.value == ":=":
                raise RAError("ra.err.assignment_name", t.pos)
            if t.kind == "op" and t.value == "(":
                raise RAError("ra.err.round_brackets", t.pos)
            raise RAError("ra.err.unexpected", t.pos, token=t.value or "?")
        return prog

    # -------------------------------------------------------------- relational expressions
    def parse_expr(self):
        left = self.parse_operand()
        while True:
            t = self.tok
            if t.kind == "op" and t.value in BINARY_OPS:
                self.take()
                right = self.parse_operand()
                left = Binary(BINARY_OPS[t.value], left, right, None, t.pos, self.toks[self.i - 1].end)
                continue
            if t.kind == "op" and t.value in THETA_OPS:
                theta = self.try_theta()
                if theta is None:
                    break
                op, cond = theta
                right = self.parse_operand()
                left = Binary(op, left, right, cond, t.pos, self.toks[self.i - 1].end)
                continue
            break
        return left

    def try_theta(self) -> tuple[str, object] | None:
        """At '[', '<', '!<' or '![': a Θ-operation 'open cond close' followed by an operand.

        Only '[' is ambiguous (a projection also starts with it): there the parser backtracks and
        returns None. The other openings can only be a Θ-operation, so their errors are reported."""
        start = self.i
        opening = self.take().value
        try:
            cond = self.parse_cond()
            closings = THETA_OPS[opening]
            if not (self.tok.kind == "op" and self.tok.value in closings):
                raise self.error_expected(" / ".join(f"'{c}'" for c in closings))
            closing = self.take().value
            if not self.starts_operand():
                raise self.error_expected("relace / relation")
            return closings[closing], cond
        except RAError:
            if opening != "[":
                raise
            self.i = start
            return None

    def parse_operand(self):
        t = self.tok
        if t.kind == "name":
            self.take()
            node = Relation(t.value, t.pos, t.end)
        elif self.is_op("{"):
            self.take()
            node = self.parse_expr()
            self.expect("}", "'}'")
        elif self.is_op("("):
            raise RAError("ra.err.round_brackets", t.pos)
        elif t.kind == "eof":
            raise self.error_expected("relace / relation")
        else:
            raise RAError("ra.err.expected_relation", t.pos, got=t.value)
        start = t.pos
        while True:
            if self.is_op("("):
                self.take()
                cond = self.parse_cond()
                self.expect(")", "')'")
                node = Selection(node, cond, start, self.toks[self.i - 1].end)
                continue
            if self.is_op("["):
                save = self.i
                if self.try_theta() is not None:     # '[cond]S' is a Θ-join: leave it to parse_expr
                    self.i = save
                    break
                self.take()
                items = self.parse_items()
                self.expect("]", "']'")
                node = Projection(node, items, start, self.toks[self.i - 1].end)
                continue
            break
        return node

    def parse_items(self) -> list[ProjItem]:
        items = []
        if self.is_op("]"):
            raise RAError("ra.err.empty_projection", self.tok.pos)
        while True:
            attr = self.parse_attr()
            alias = None
            if self.is_op(*RENAME):
                self.take()
                if self.tok.kind in ("name", "qname"):
                    alias = self.take().value
                else:
                    raise self.error_expected("nový název / new name")
            items.append(ProjItem(attr, alias))
            if not self.is_op(","):
                return items
            self.take()

    def parse_attr(self) -> AttrRef:
        t = self.tok
        if t.kind != "name":
            raise self.error_expected("atribut / attribute")
        self.take()
        if self.is_op(".") and self.peek().kind == "name":
            self.take()
            name = self.take()
            return AttrRef(t.value, name.value, t.pos)
        return AttrRef(None, t.value, t.pos)

    # -------------------------------------------------------------- conditions
    def parse_cond(self):
        pos = self.tok.pos
        args = [self.parse_and()]
        while self.is_op("∨"):
            self.take()
            args.append(self.parse_and())
        return args[0] if len(args) == 1 else BoolOp("or", args, pos)

    def parse_and(self):
        pos = self.tok.pos
        args = [self.parse_not()]
        while self.is_op("∧"):
            self.take()
            args.append(self.parse_not())
        return args[0] if len(args) == 1 else BoolOp("and", args, pos)

    def parse_not(self):
        if self.is_op("¬"):
            pos = self.take().pos
            return BoolOp("not", [self.parse_not()], pos)
        if self.is_op("("):
            save = self.i
            self.take()
            try:
                inner = self.parse_cond()
                self.expect(")")
                if not (self.tok.kind == "op" and (self.tok.value in CMP_OPS or self.tok.value in ARITH_OPS)):
                    return inner
            except RAError:
                pass
            self.i = save            # '(a + b) > 3': the bracket belongs to the arithmetic
        return self.parse_cmp()

    def parse_cmp(self):
        left = self.parse_arith()
        t = self.tok
        if not (t.kind == "op" and t.value in CMP_OPS):
            raise RAError("ra.err.expected_comparison", t.pos, got=t.value or "konec / end")
        self.take()
        right = self.parse_arith()
        return Cmp(CMP_OPS[t.value], left, right, t.pos)

    def parse_arith(self):
        node = self.parse_term()
        while self.is_op("+", "-") and not self.is_op("->"):
            op = self.take()
            node = Arith(op.value, node, self.parse_term(), op.pos)
        return node

    def parse_term(self):
        node = self.parse_factor()
        while self.is_op("*", "/"):
            op = self.take()
            node = Arith(op.value, node, self.parse_factor(), op.pos)
        return node

    def parse_factor(self):
        t = self.tok
        if t.kind == "number":
            self.take()
            return Const(t.value, "number", t.pos)
        if t.kind == "string":
            self.take()
            return Const(t.value, "string", t.pos)
        if t.kind == "name":
            return self.parse_attr()
        if self.is_op("-"):
            self.take()
            return Arith("neg", self.parse_factor(), None, t.pos)
        if self.is_op("("):
            self.take()
            node = self.parse_arith()
            self.expect(")", "')'")
            return node
        if t.kind == "qname":
            raise RAError("ra.err.double_quotes", t.pos)
        raise self.error_expected("hodnota nebo atribut / value or attribute")


def parse(src: str) -> Program:
    return Parser(src).parse_program()
