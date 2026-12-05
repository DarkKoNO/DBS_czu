"""Data model (ERD): the server prepares the model (tables, keys, cardinalities, positions), the browser
draws it (app/static/erd.js) – tables can be dragged, a click on a name inserts it into the editor.

Positions: the default layout of each dataset (erd_layout.yaml, edited by the administrator in the layout
editor) and the tables the user moved (app.storage.user "erd_pos", per diagram key).
"""
from __future__ import annotations

import html
import json
import re

from nicegui import background_tasks, run, ui

from ..db import datasets
from ..db.engine import TableInfo, dataset_of
from .context import PageContext

# the same box geometry as erd.js (used to stack the datasets of an "all tables" diagram)
BOX_W, HEAD_H, ROW_H = 175, 21, 16
STACK_GAP = 60
POS_KEY = "erd_pos"                 # app.storage.user: {diagram key: {table: [x, y]}}


def box_height(t: TableInfo) -> int:
    return HEAD_H + ROW_H * len(t.columns) + 3


def relations(tables: list[TableInfo]) -> list[dict]:
    """Foreign keys with cardinalities from the constraints.

    parent side (the referenced table): max 1; min 1 when every FK column is NOT NULL (or in the PK)
    child side (the table with the FK): min 0 (cannot be declared in SQL); max 1 when the FK columns are the
    whole primary key (1:1), otherwise N. UNIQUE constraints are not read (yet)."""
    names = {t.name for t in tables}
    out = []
    for t in tables:
        cols = {c.name: c for c in t.columns}
        pk = {c.name for c in t.columns if c.pk}
        for fk in t.foreign_keys:
            if fk.ref_table not in names or not fk.columns:
                continue
            out.append({"from": t.name, "col": fk.columns[0], "to": fk.ref_table,
                        "tcol": fk.ref_columns[0] if fk.ref_columns else "",
                        "parentMin1": all(cols[c].not_null or cols[c].pk for c in fk.columns if c in cols),
                        "childMax1": bool(pk) and set(fk.columns) == pk,
                        # the FK is part of the primary key: identifying relationship (weak entity)
                        "ident": bool(set(fk.columns) & pk)})
    return out


def default_positions(tables: list[TableInfo]) -> dict[str, list[int]]:
    """The saved layouts of the datasets the tables belong to; several datasets are stacked below each
    other. Tables without a saved position are placed by the browser."""
    groups: dict[str, list[TableInfo]] = {}
    for t in tables:
        ds = dataset_of(t.name)
        if ds:
            groups.setdefault(ds, []).append(t)
    out: dict[str, list[int]] = {}
    y_off = 0
    for ds_name in [n for n in datasets.load() if n in groups]:
        layout = datasets.load()[ds_name].layout()
        pos = {t.name: layout[t.name] for t in groups[ds_name] if t.name in layout}
        if not pos:
            continue
        x0 = min(p[0] for p in pos.values())
        y0 = min(p[1] for p in pos.values())
        for name, (x, y) in pos.items():
            out[name] = [x - x0, y - y0 + y_off]
        heights = {t.name: box_height(t) for t in groups[ds_name]}
        y_off += max(p[1] - y0 + heights[n] for n, p in pos.items()) + STACK_GAP
    return out


def tables_in(text: str) -> list[str]:
    """The sample tables a SQL (or relational algebra) text uses, in their dataset order."""
    words = {w.lower() for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text or "")}
    return [t for ds in datasets.load().values() for t in ds.tables if t in words]


def erd_tables_attr(text: str) -> str:
    """Value of the data-erd-tables attribute of an exercise / example card (erd.js reads it)."""
    return html.escape(",".join(tables_in(text)), quote=True)


def diagram_key(dataset: str | None) -> str:
    return dataset or "all"


def erd_model(tables: list[TableInfo], highlighted: set[str] | list[str] | None = None, *,
              key: str = "all", user_pos: dict | None = None, mode: str = "view",
              reset_title: str = "", hl_title: str = "") -> dict:
    defaults = default_positions(tables)
    names = {t.name for t in tables}
    custom = {k: [int(v[0]), int(v[1])] for k, v in (user_pos or {}).items()
              if k in names and isinstance(v, (list, tuple)) and len(v) == 2}
    return {
        "key": key, "mode": mode, "hl": sorted(set(highlighted or [])), "resetTitle": reset_title, "hlTitle": hl_title,
        "tables": [{"name": t.name, "view": t.is_view,
                    "cols": [{"n": c.name, "t": c.type.lower(), "pk": c.pk, "nn": bool(c.not_null or c.pk),
                              "fk": list(c.fk) if c.fk else None}
                             for c in t.columns]} for t in tables],
        "fks": relations(tables),
        "defaults": defaults,
        "pos": {**defaults, **custom},
        "custom": bool(custom),
    }


def erd_html(model: dict) -> str:
    """The element erd.js turns into the diagram."""
    return f'<div class="erd-host" data-model="{html.escape(json.dumps(model, ensure_ascii=False), quote=True)}"></div>'


def ctx_model(ctx: PageContext, tables: list[TableInfo], dataset: str | None) -> dict:
    """The model of a page diagram; the highlight follows the editor the user works in (erd.js)."""
    key = diagram_key(dataset)
    return erd_model(tables, key=key, user_pos=(ctx.storage.get(POS_KEY) or {}).get(key),
                     reset_title=ctx.t("erd.reset_layout"), hl_title=ctx.t("erd.hl_editor"))


def save_user_positions(ctx: PageContext, args) -> None:
    """Event erd_pos from erd.js: the user moved a table (pos None = back to the default layout)."""
    a = args[0] if isinstance(args, list) and args else args
    if not isinstance(a, dict) or not isinstance(a.get("key"), str):
        return
    allpos = dict(ctx.storage.get(POS_KEY) or {})
    pos = a.get("pos")
    if isinstance(pos, dict):
        allpos[a["key"]] = {str(k): [int(v[0]), int(v[1])] for k, v in pos.items()
                            if isinstance(v, (list, tuple)) and len(v) == 2}
    else:
        allpos.pop(a["key"], None)
    ctx.storage[POS_KEY] = allpos


def only_dataset(tables: list[TableInfo], dataset: str | None) -> list[TableInfo]:
    """Tables of one sample dataset plus the tables the student created (None = all tables)."""
    if dataset is None:
        return tables
    return [t for t in tables if dataset_of(t.name) in (dataset, None)]


def render_erd(ctx: PageContext, *, expanded: bool = False, dataset: str | None = "cinema") -> None:
    """Collapsible ERD panel."""
    caption = ctx.t("erd.title")
    key = "erd_open"
    with ui.expansion(caption, icon="schema", value=expanded or bool(ctx.storage.get(key, False))) \
            .classes("w-full erd-panel").props("dense header-class=text-weight-medium") as exp:
        exp.on_value_change(lambda e: ctx.storage.__setitem__(key, e.value))
        holder = ui.column().classes("w-full erd")
        ui.label(ctx.t("erd.hint")).classes("text-xs text-grey-7")

    async def draw() -> None:
        tables = only_dataset(await run.io_bound(ctx.engine.tables, ctx.sandbox), dataset)
        holder.clear()
        with holder:
            ui.html(erd_html(ctx_model(ctx, tables, dataset)), sanitize=False).classes("w-full")

    ui.timer(0, draw, once=True)
    ctx.on_change(lambda: background_tasks.create(draw()))
