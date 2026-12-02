"""HTML rendering of result tables with highlighting (same look as the study document).

A plain HTML table is used instead of ui.table, because every row and cell can have its own
colour and rows can be crossed out.
"""
from __future__ import annotations

import html

from nicegui import ui

from ..db.engine import format_value
from ..tables import TableData


def _cell(v) -> tuple[str, bool]:
    text = format_value(v)
    if text is None:
        return '<span class="null">NULL</span>', False
    numeric = isinstance(v, (int, float)) and not isinstance(v, bool)
    return html.escape(text), numeric


def table_html(data: TableData, *, empty_text: str = "(no rows – the result is empty)",
               truncated_text: str = "") -> str:
    if data.empty_statement:
        return f'<div class="rt-msg">{html.escape(data.message or "OK")}</div>'
    parts = ['<div class="rt-wrap"><table class="rt"><thead><tr>']
    parts += [f"<th>{html.escape(str(c))}</th>" for c in data.columns]
    parts.append("</tr></thead><tbody>")
    st = data.styling
    if not data.rows:
        parts.append(f'<tr><td colspan="{max(1, len(data.columns))}" class="rt-empty">{html.escape(empty_text)}</td></tr>')
    for i, row in enumerate(data.rows):
        classes = []
        if st and i < len(st.row_colors) and st.row_colors[i]:
            classes.append(f"hl-{st.row_colors[i]}")
        if st and i in st.strike:
            classes.append("strike")
        parts.append(f'<tr class="{" ".join(classes)}">' if classes else "<tr>")
        for j, v in enumerate(row):
            text, numeric = _cell(v)
            cls = []
            if numeric:
                cls.append("num")
            if st and (i, j) in st.cells:
                cls.append(f"hl-{st.cells[(i, j)]}")
            parts.append(f'<td class="{" ".join(cls)}">{text}</td>' if cls else f"<td>{text}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table></div>")
    if data.truncated and truncated_text:
        parts.append(f'<div class="rt-empty">{html.escape(truncated_text)}</div>')
    return "".join(parts)


def error_html(message: str) -> str:
    return f'<pre class="sql-error">{html.escape(message)}</pre>'


def render_table(data: TableData, caption: str | None = None, *, empty_text: str, truncated_text: str = "",
                 stored_text: str | None = None, legend_html: str | None = None) -> None:
    with ui.column().classes("gap-0 max-w-full"):
        if caption or (data.stored and stored_text):
            badge = f' <span class="stored-badge">{html.escape(stored_text)}</span>' if data.stored and stored_text else ""
            ui.html(f'<div class="rt-caption">{html.escape(caption or "")}{badge}</div>', sanitize=False)
        if data.error:
            ui.html(error_html(data.error), sanitize=False)
            if not data.columns:
                return
        ui.html(table_html(data, empty_text=empty_text, truncated_text=truncated_text), sanitize=False)
        if legend_html:
            ui.html(f'<div class="rt-legend">{legend_html}</div>', sanitize=False)
