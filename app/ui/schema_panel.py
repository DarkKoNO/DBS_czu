"""Compact list of the tables and their columns next to an editor.

A table can be expanded / collapsed; a click on a column inserts its name into the active editor at the
cursor (Shift+click inserts table.column), the ⤵ icon inserts the table name, the ▦ icon opens the table
window. Plain HTML (<details>), so expanding and inserting run in the browser without a round trip.
"""
from __future__ import annotations

import html
import json

from ..db import datasets
from ..db.engine import DATASETS, TableInfo, dataset_of
from .context import PageContext


def _js(fn: str, *args: str) -> str:
    return html.escape(f"{fn}({', '.join(json.dumps(a) for a in args)})", quote=True)


def _table_html(ctx: PageContext, t: TableInfo, open_: bool) -> str:
    name = t.name
    cols = []
    for c in t.columns:
        marks = ("🔑" if c.pk else "") + ("🔗" if c.fk else "")
        ref = f" → {c.fk[0]}.{c.fk[1]}" if c.fk else ""
        title = f"{c.type}{ref} – {ctx.t('schema.insert_col')}"
        cols.append(f'<li class="sp-col" title="{html.escape(title, quote=True)}" onmousedown="event.preventDefault()" '
                    f'onclick="{_js("stInsertName", name, c.name)}">'
                    f'<span class="sp-cname{" sp-pk" if c.pk else ""}">{html.escape(c.name)}</span>'
                    f'<span class="sp-ctype">{marks} {html.escape(c.type.lower())}</span></li>')
    view = f' <span class="sp-view">view</span>' if t.is_view else ""
    count = f'<span class="sp-count">{t.row_count}</span>' if t.row_count is not None else ""
    return (f'<details class="sp-table"{" open" if open_ else ""}><summary>'
            f'<span class="sp-tname">{html.escape(name)}</span>{view}{count}'
            f'<button type="button" class="sp-btn" title="{html.escape(ctx.t("schema.insert_table"), quote=True)}" '
            f'onmousedown="event.preventDefault()" onclick="event.preventDefault(); {_js("stInsertName", name, "")}">⤵</button>'
            f'<button type="button" class="sp-btn" title="{html.escape(ctx.t("schema.open_table"), quote=True)}" '
            f'onclick="event.preventDefault(); emitEvent(\'table_click\', {html.escape(json.dumps(name), quote=True)})">▦</button>'
            f'</summary><ul>{"".join(cols)}</ul></details>')


def schema_html(ctx: PageContext, tables: list[TableInfo], first: str | None = None, note: str = "") -> str:
    """Tables grouped by dataset (the dataset `first` on top), then the tables the user created."""
    groups: dict[str | None, list[TableInfo]] = {}
    for t in sorted(tables, key=lambda t: t.name):
        groups.setdefault(dataset_of(t.name), []).append(t)
    order = sorted(groups, key=lambda d: (d is None, d != first, list(DATASETS).index(d) if d in DATASETS else 0))
    parts = [f'<div class="sp-hint">{html.escape(ctx.t("schema.hint"))}</div>']
    if note:
        parts.append(f'<div class="sp-note">{html.escape(note)}</div>')
    if not tables:
        parts.append(f'<div class="sp-note">{html.escape(ctx.t("schema.no_tables"))}</div>')
    for d in order:
        all_sets = datasets.load()
        title = all_sets[d].text("title", ctx.lang) if d in all_sets else (d or ctx.t("schema.own_tables"))
        tables_html = "".join(_table_html(ctx, t, False) for t in groups[d])
        parts.append(f'<details class="sp-group"{" open" if d == first or d is None else ""}>'
                     f'<summary>{html.escape(title)}</summary>{tables_html}</details>')
    return f'<div class="schema-panel">{"".join(parts)}</div>'
