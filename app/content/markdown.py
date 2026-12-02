"""Markdown -> HTML for content texts, plus SQL syntax highlighting.

Extensions of normal Markdown:
- [[movie]]          clickable table chip (opens the floating table window),
- {{g|text}}         coloured text (g, r, y, b, o, p, t, gr, k), also inside SQL,
- ```sql blocks      rendered with the same SQL highlighter as the examples.
"""
from __future__ import annotations

import html
import re

import markdown2

from ..db.engine import MARK

TABLE_LINK = re.compile(r"\[\[([A-Za-z_][A-Za-z0-9_]*)\]\]")
SQL_FENCE = re.compile(r"```sql[ \t]*\n(.*?)```", re.S | re.I)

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
    # protect inline code from [[...]] / {{...}} processing
    codes: list[str] = []

    def keep_code(m: re.Match) -> str:
        codes.append(m.group(0))
        return f"INLINECODE{len(codes) - 1}END"

    text = re.sub(r"`[^`\n]+`", keep_code, text)
    text = _inline(text)
    text = re.sub(r"INLINECODE(\d+)END", lambda m: codes[int(m.group(1))], text)
    out = markdown2.markdown(text, extras=["tables", "fenced-code-blocks", "cuddled-lists", "strike"])
    out = re.sub(r"(?:<p>)?SQLBLOCK(\d+)END(?:</p>)?", lambda m: blocks[int(m.group(1))], out)
    return out


def plain_text(text: str | None) -> str:
    """Text without Markdown and marks (for the search index)."""
    if not text:
        return ""
    text = MARK.sub(lambda m: m.group(2), text)
    text = TABLE_LINK.sub(lambda m: m.group(1), text)
    return re.sub(r"[`*_#>|]", " ", text)
