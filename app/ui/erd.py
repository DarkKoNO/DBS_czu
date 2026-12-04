"""ERD of the database as SVG, generated from the database metadata (Engine.tables)."""
from __future__ import annotations

import html
import json
from pathlib import Path

import yaml
from nicegui import background_tasks, run, ui

from ..db.engine import TableInfo, dataset_of
from .context import PageContext

LAYOUT_FILE = Path(__file__).resolve().parent.parent / "db" / "erd_layout.yaml"
# compact boxes; erd_layout.yaml keeps its (wider) grid and is scaled by LAYOUT_SX / LAYOUT_SY
BOX_W, HEAD_H, ROW_H, GAP = 150, 19, 14.5, 24
LAYOUT_SX, LAYOUT_SY = 170 / 240, 0.8
ICON_W = 18                      # the "show data" icon at the right end of the header


def load_layout() -> dict[str, tuple[float, float]]:
    try:
        data = yaml.safe_load(LAYOUT_FILE.read_text(encoding="utf-8")) or {}
        return {k: (20 + (int(v["x"]) - 20) * LAYOUT_SX, 20 + (int(v["y"]) - 20) * LAYOUT_SY)
                for k, v in data.items()}
    except (OSError, yaml.YAMLError, KeyError, TypeError, ValueError):
        return {}


def _positions(tables: list[TableInfo], layout: dict[str, tuple[float, float]]) -> dict[str, tuple[float, float]]:
    pos = {t.name: layout[t.name] for t in tables if t.name in layout}
    bottom = max((y + HEAD_H + ROW_H * len(t.columns) for t in tables if t.name in pos
                  for (x, y) in [pos[t.name]]), default=0)
    x, y, row_h = 20, bottom + GAP + 10 if pos else 20, 0
    for t in tables:
        if t.name in pos:
            continue
        if x + BOX_W > 900:
            x, y, row_h = 20, y + row_h + GAP, 0
        pos[t.name] = (x, y)
        row_h = max(row_h, HEAD_H + ROW_H * len(t.columns))
        x += BOX_W + GAP
    return pos


def _js(fn: str, *args: str) -> str:
    return html.escape(f"{fn}({', '.join(json.dumps(a) for a in args)})", quote=True)


def erd_svg(tables: list[TableInfo], highlighted: set[str] | None = None,
            layout: dict[str, tuple[float, float]] | None = None) -> str:
    """Compact relational diagram. A click on a table or column name inserts it into the editor the
    user worked in last (stInsertName; without an editor it opens the table window); the ▦ icon in the
    header opens the window with the table data."""
    highlighted = highlighted or set()
    layout = load_layout() if layout is None else layout
    pos = _positions(tables, layout)
    by_name = {t.name: t for t in tables}
    width = max((x + BOX_W for x, _ in pos.values()), default=200) + 50   # room for FK loops on the right
    height = max((pos[t.name][1] + HEAD_H + ROW_H * len(t.columns) for t in tables), default=100) + 16

    def col_y(t: TableInfo, col: str) -> float:
        x, y = pos[t.name]
        names = [c.name for c in t.columns]
        i = names.index(col) if col in names else 0
        return y + HEAD_H + ROW_H * i + ROW_H / 2

    lines = []
    for t in tables:
        for fk in t.foreign_keys:
            parent = by_name.get(fk.ref_table)
            if parent is None or not fk.columns:
                continue
            cx, _ = pos[t.name]
            px, _ = pos[parent.name]
            y1 = col_y(t, fk.columns[0])
            y2 = col_y(parent, fk.ref_columns[0] if fk.ref_columns else "")
            if abs(cx - px) < BOX_W / 2:            # same column -> loop on the right side
                x1 = x2 = cx + BOX_W
                path = f"M{x1},{y1} C{x1 + 36},{y1} {x2 + 36},{y2} {x2},{y2}"
            else:
                if cx > px:
                    x1, x2 = cx, px + BOX_W
                else:
                    x1, x2 = cx + BOX_W, px
                mid = (x1 + x2) / 2
                path = f"M{x1},{y1} C{mid},{y1} {mid},{y2} {x2},{y2}"
            hot = t.name in highlighted and parent.name in highlighted
            color = "#C00000" if hot else "#7F98B5"
            lines.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{2 if hot else 1.2}" '
                         f'marker-end="url(#erd-arrow)"/>')

    boxes = []
    for t in tables:
        x, y = pos[t.name]
        h = HEAD_H + ROW_H * len(t.columns)
        hot = t.name in highlighted
        head = "#C55A11" if hot else ("#5B6B7B" if t.is_view else "#1F4E79")
        fill = "#FFF2CC" if hot else "#FFFFFF"
        name = html.escape(t.name)
        insert_table = _js("stErdInsert", t.name, "")
        open_table = _js("emitEvent", "table_click", t.name)
        parts = [f'<g class="erd-table">',
                 f'<rect class="erd-box" x="{x}" y="{y}" width="{BOX_W}" height="{h}" rx="3" fill="{fill}" '
                 f'stroke="{head}" stroke-width="{2.2 if hot else 1.1}"/>',
                 f'<rect x="{x}" y="{y}" width="{BOX_W}" height="{HEAD_H}" rx="3" fill="{head}"/>',
                 f'<g class="erd-name" onmousedown="event.preventDefault()" onclick="{insert_table}">'
                 f'<title>{name}</title>'
                 f'<rect x="{x}" y="{y}" width="{BOX_W - ICON_W}" height="{HEAD_H}" fill="transparent"/>'
                 f'<text x="{x + 6}" y="{y + 13.5}" fill="#fff" font-weight="bold" font-size="12">{name}'
                 f'{" (view)" if t.is_view else ""}</text></g>',
                 f'<g class="erd-open" onmousedown="event.preventDefault()" onclick="{open_table}">'
                 f'<title>▦ {name}</title>'
                 f'<rect x="{x + BOX_W - ICON_W}" y="{y + 2}" width="{ICON_W - 2}" height="{HEAD_H - 4}" rx="2" '
                 f'fill="rgba(255,255,255,.18)"/>'
                 f'<text x="{x + BOX_W - ICON_W / 2 - 1}" y="{y + 13.5}" fill="#fff" font-size="11" '
                 f'text-anchor="middle">▦</text></g>']
        for i, c in enumerate(t.columns):
            ry = y + HEAD_H + ROW_H * i
            cy = ry + 10.8
            mark = ("PK " if c.pk else "") + ("FK" if c.fk else "")
            deco = ' text-decoration="underline"' if c.pk else ""
            weight = ' font-weight="bold"' if c.pk else ""
            tip = html.escape(f"{t.name}.{c.name}: {c.type}" + (f" → {c.fk[0]}" if c.fk else ""))
            parts.append(f'<g class="erd-col" onmousedown="event.preventDefault()" '
                         f'onclick="{_js("stErdInsert", t.name, c.name)}"><title>{tip}</title>'
                         f'<rect x="{x + 1}" y="{ry}" width="{BOX_W - 2}" height="{ROW_H}" fill="transparent"/>'
                         f'<text x="{x + 6}" y="{cy}" font-size="10.5" fill="#222"{deco}{weight}>{html.escape(c.name)}</text>'
                         f'<text x="{x + BOX_W - 5}" y="{cy}" font-size="8.5" fill="#C55A11" text-anchor="end" '
                         f'font-weight="bold">{mark.strip()}</text></g>')
        parts.append("</g>")
        boxes.append("".join(parts))

    return (f'<svg viewBox="0 0 {width:.0f} {height:.0f}" xmlns="http://www.w3.org/2000/svg" '
            f'font-family="Segoe UI, Arial, sans-serif">'
            '<defs><marker id="erd-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
            'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#7F98B5"/></marker></defs>'
            + "".join(lines) + "".join(boxes) + "</svg>")


def only_dataset(tables: list[TableInfo], dataset: str | None) -> list[TableInfo]:
    """Tables of one sample dataset plus the tables the student created (None = all tables)."""
    if dataset is None:
        return tables
    return [t for t in tables if dataset_of(t.name) in (dataset, None)]


def render_erd(ctx: PageContext, highlighted: list[str] | None = None, *, expanded: bool = False,
               dataset: str | None = "cinema") -> None:
    """Collapsible ERD panel. Tables of the page are highlighted; click opens a table window."""
    hl = set(highlighted or [])
    caption = ctx.t("erd.title")
    if hl:
        caption += " – " + ctx.t("erd.used", tables=", ".join(sorted(hl)))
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
            ui.html(erd_svg(tables, hl), sanitize=False).classes("w-full")

    ui.timer(0, draw, once=True)
    ctx.on_change(lambda: background_tasks.create(draw()))
