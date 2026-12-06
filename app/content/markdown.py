"""Markdown -> HTML for content texts, plus SQL syntax highlighting.

Extensions of normal Markdown:
- [[movie]]          clickable table chip (opens the floating table window),
- {{g|text}}         coloured text (g, r, y, b, o, p, t, gr, k), also inside SQL,
- ```sql blocks      rendered with the same SQL highlighter as the examples,
- ```ra blocks       relational algebra with coloured operators,
- ```rel blocks      small abstract relations side by side (R, S, a1, b1 …), see rel_block(),
- ```relschema       a relational schema in the notation of the course: emp(#emp_id, *name), r[a] ⊆ s[b]
                     (key underlined, see relschema.py),
- {{er:id}}          a conceptual (E-R) diagram of the topic (the loader tags it {{er:topic/id|lang}}, see diagram.py).
"""
from __future__ import annotations

import html
import re

import markdown2

from ..db.engine import MARK
from . import diagram, relschema

TABLE_LINK = re.compile(r"\[\[([A-Za-z_][A-Za-z0-9_]*)\]\]")
SQL_FENCE = re.compile(r"```sql[ \t]*\n(.*?)```", re.S | re.I)
RA_FENCE = re.compile(r"```ra[ \t]*\n(.*?)```", re.S | re.I)
REL_FENCE = re.compile(r"```rel[ \t]*\n(.*?)```", re.S | re.I)

KEYWORDS = set("""
SELECT FROM WHERE AND OR NOT NULL IS IN LIKE ILIKE BETWEEN ORDER BY GROUP HAVING ASC DESC DISTINCT ALL AS
JOIN INNER LEFT RIGHT FULL OUTER CROSS NATURAL ON USING UNION INTERSECT EXCEPT MINUS EXISTS ANY SOME
CASE WHEN THEN ELSE END CAST COALESCE NULLIF WITH RECURSIVE LIMIT OFFSET FETCH FIRST NEXT ROWS ROW ONLY
INSERT INTO VALUES UPDATE SET DELETE MERGE CREATE TABLE VIEW INDEX DROP ALTER ADD COLUMN CONSTRAINT
PRIMARY KEY FOREIGN REFERENCES UNIQUE CHECK DEFAULT CASCADE RESTRICT NO ACTION TRUNCATE RENAME TO
GRANT REVOKE ROLE USER PUBLIC OPTION COMMIT ROLLBACK SAVEPOINT BEGIN TRANSACTION RELEASE START
INTEGER INT SMALLINT BIGINT NUMERIC DECIMAL REAL DOUBLE PRECISION FLOAT CHAR VARCHAR TEXT DATE TIME
TIMESTAMP INTERVAL BOOLEAN TRUE FALSE UNKNOWN NULLS LAST ESCAPE COUNT SUM AVG MIN MAX
""".split())

_TOKEN = re.compile(r"(--[^\n]*)|('(?:[^']|'')*')|(\"[^\"]*\")|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z0-9_]*)|(\s+)|(.)", re.S)


def _sql_tokens_html(sql: str) -> str:
    out = []
    for m in _TOKEN.finditer(sql):
        comment, string, quoted, number, word, space, other = m.groups()
        if comment:
            out.append(f'<span class="sq-c">{html.escape(comment)}</span>')
        elif string:
            out.append(f'<span class="sq-s">{html.escape(string)}</span>')
        elif quoted:
            out.append(f'<span class="sq-q">{html.escape(quoted)}</span>')
        elif number:
            out.append(f'<span class="sq-n">{number}</span>')
        elif word:
            if word.upper() in KEYWORDS:
                out.append(f'<span class="sq-k">{word}</span>')
            else:
                out.append(html.escape(word))
        else:
            out.append(html.escape(space or other or ""))
    return "".join(out)


def sql_to_html(sql: str) -> str:
    """SQL with keyword colours and {{x|...}} highlight marks (inner HTML of a <pre>)."""
    sql = sql.strip("\n")
    parts, pos = [], 0
    for m in MARK.finditer(sql):
        parts.append(_sql_tokens_html(sql[pos:m.start()]))
        parts.append(f'<span class="hl-mark hl-{html.escape(m.group(1))}">{_sql_tokens_html(m.group(2))}</span>')
        pos = m.end()
    parts.append(_sql_tokens_html(sql[pos:]))
    return "".join(parts)


def sql_block(sql: str) -> str:
    return f'<pre class="sql-code">{sql_to_html(sql)}</pre>'


_RA_TOKEN = re.compile(r"""('(?:[^']|'')*')|("[^"]*")|(\b\d+(?:\.\d+)?\b)|([^\W\d]\w*)(\s*:=)?|(\s+)"""
                       r"""|(:=|!<\*|!\*>|!<|!\[|<\*|\*>|->|<=|>=|!=|<>|[*×∪∩\\÷∧∨¬→⊆⊂=<>+/\-])|(.)""", re.S)
_RA_SET = {"∪", "∩", "\\", "÷", "×", "-"}
_RA_LOGIC = {"∧", "∨", "¬", "=", "!=", "<>", "<", ">", "<=", ">=", "+", "/"}


def ra_to_html(src: str) -> str:
    """Relational algebra with coloured operators (inner HTML of a <pre>)."""
    out = []
    for m in _RA_TOKEN.finditer(src.strip("\n")):
        string, qname, number, name, assign, space, op, other = m.groups()
        if string:
            out.append(f'<span class="sq-s">{html.escape(string)}</span>')
        elif qname:
            out.append(f'<span class="sq-q">{html.escape(qname)}</span>')
        elif number:
            out.append(f'<span class="sq-n">{number}</span>')
        elif name:
            if assign:
                out.append(f'<span class="ra-var">{html.escape(name)}</span>{html.escape(assign[:-2])}'
                           '<span class="ra-op">:=</span>')
            else:
                out.append(html.escape(name))
        elif op:
            cls = "ra-logic" if op in _RA_LOGIC else "ra-set" if op in _RA_SET else "ra-op"
            out.append(f'<span class="{cls}">{html.escape(op)}</span>')
        elif other in ("[", "]", "{", "}", "(", ")"):
            out.append(f'<span class="ra-br">{html.escape(other)}</span>')
        else:
            out.append(html.escape(space or other or ""))
    return "".join(out)


def ra_block(src: str) -> str:
    return f'<pre class="sql-code ra-code">{ra_to_html(src)}</pre>'


def rel_block(src: str, empty_text: str = "∅") -> str:
    """Abstract relations in a row. Each table starts with 'Name: A, B' (the name may be RA, e.g. 'R <* S'),
    then rows 'a1, b1'; a line '--- op' starts the next table and shows op between the two (op may be empty)."""
    parts: list[str] = []
    cur: list[str] = []

    def flush() -> None:
        if not cur:
            return
        head, *rows = cur
        name, _, cols = head.partition(":")
        cols_l = [c.strip() for c in cols.split(",") if c.strip()]
        body = "".join("<tr>" + "".join(f"<td>{html.escape(v.strip())}</td>" for v in r.split(",")) + "</tr>"
                       for r in rows)
        if not rows:
            body = f'<tr><td class="rel-empty" colspan="{max(len(cols_l), 1)}">{html.escape(empty_text)}</td></tr>'
        th = "".join(f"<th>{html.escape(c)}</th>" for c in cols_l)
        parts.append(f'<div class="rel-tab"><div class="rel-cap">{ra_to_html(name.strip())}</div>'
                     f'<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>')
        cur.clear()

    for line in src.strip("\n").splitlines():
        line = line.strip()
        if line.startswith("---"):
            flush()
            op = line[3:].strip()
            if op:
                parts.append(f'<div class="rel-op">{ra_to_html(op)}</div>')
        elif line:
            cur.append(line)
    flush()
    return f'<div class="rel-row">{"".join(parts)}</div>'


def code_block(code: str, language: str = "sql") -> str:
    return ra_block(code) if language == "ra" else sql_block(code)


def table_chip(name: str) -> str:
    return (f'<span class="table-chip" role="button" tabindex="0" '
            f'onclick="emitEvent(\'table_click\', \'{name}\')">{name}</span>')


def _inline(text: str) -> str:
    text = TABLE_LINK.sub(lambda m: table_chip(m.group(1)), text)
    text = MARK.sub(lambda m: f'<span class="hl-mark hl-{html.escape(m.group(1))}">{m.group(2)}</span>', text)
    return text


def render(text: str | None) -> str:
    """Content Markdown -> HTML."""
    if not text:
        return ""
    blocks: list[str] = []

    def keep_sql(m: re.Match) -> str:
        blocks.append(sql_block(m.group(1)))
        return f"\n\nSQLBLOCK{len(blocks) - 1}END\n\n"

    text = SQL_FENCE.sub(keep_sql, text)

    def keep_ra(m: re.Match) -> str:
        blocks.append(ra_block(m.group(1)))
        return f"\n\nSQLBLOCK{len(blocks) - 1}END\n\n"

    text = RA_FENCE.sub(keep_ra, text)

    def keep_rel(m: re.Match) -> str:
        blocks.append(rel_block(m.group(1)))
        return f"\n\nSQLBLOCK{len(blocks) - 1}END\n\n"

    text = REL_FENCE.sub(keep_rel, text)

    def keep_relschema(m: re.Match) -> str:
        blocks.append(relschema.block_html(m.group(1)))
        return f"\n\nSQLBLOCK{len(blocks) - 1}END\n\n"

    text = relschema.FENCE.sub(keep_relschema, text)

    def keep_er(m: re.Match) -> str:
        blocks.append(diagram.diagram_html(m.group(1), m.group(2)))
        return f"\n\nSQLBLOCK{len(blocks) - 1}END\n\n"

    text = diagram.TAGGED.sub(keep_er, text)
    # protect inline code from [[...]] / {{...}} processing
    codes: list[str] = []

    def keep_code(m: re.Match) -> str:
        codes.append(m.group(0))
        return f"INLINECODE{len(codes) - 1}END"

    text = re.sub(r"`[^`\n]+`", keep_code, text)
    text = _inline(text)
    text = re.sub(r"INLINECODE(\d+)END", lambda m: codes[int(m.group(1))], text)
    out = markdown2.markdown(text, extras=["tables", "fenced-code-blocks", "cuddled-lists", "strike", "code-friendly",
                                                 "target-blank-links"])
    out = re.sub(r"(?:<p>)?SQLBLOCK(\d+)END(?:</p>)?", lambda m: blocks[int(m.group(1))], out)
    return out


def plain_text(text: str | None) -> str:
    """Text without Markdown and marks (for the search index)."""
    if not text:
        return ""
    text = diagram.TAGGED.sub("", text)
    text = relschema.FENCE.sub(lambda m: m.group(1).replace("#", ""), text)
    text = MARK.sub(lambda m: m.group(2), text)
    text = TABLE_LINK.sub(lambda m: m.group(1), text)
    return re.sub(r"[`*_#>|]", " ", text)
