"""Floating, draggable windows with the current data of a sandbox table (several at once)."""
from __future__ import annotations

import re

from nicegui import background_tasks, run, ui

from ..db.engine import TableInfo
from ..tables import query_sandbox
from .context import PageContext
from .result_table import error_html, table_html

MAX_WINDOWS = 8


class TableWindow:
    def __init__(self, manager: "TableWindows", name: str, x: int, y: int):
        self.manager = manager
        self.name = name
        ctx = manager.ctx
        with manager.layer:
            self.card = ui.card().classes("tw-window").style(f"left:{x}px; top:{y}px; z-index:{3001 + len(manager.windows)}")
        with self.card:
            with ui.row().classes("tw-header w-full items-center gap-1"):
                ui.icon("table_chart").classes("text-base")
                ui.label(name).classes("font-bold font-mono")
                self.meta = ui.label("").classes("text-xs opacity-80")
                ui.space()
                ui.button(icon="refresh", on_click=self.refresh).props("flat dense round size=sm color=white") \
                    .tooltip(ctx.t("window.refresh"))
                self.min_btn = ui.button(icon="minimize", on_click=self.toggle).props("flat dense round size=sm color=white")
                self.min_btn.tooltip(ctx.t("window.minimize"))
                ui.button(icon="close", on_click=self.close).props("flat dense round size=sm color=white") \
                    .tooltip(ctx.t("window.close"))
            self.body = ui.column().classes("tw-body gap-1")
        self.minimized = False

    def toggle(self) -> None:
        self.minimized = not self.minimized
        self.body.set_visibility(not self.minimized)
        self.min_btn.props(f"icon={'open_in_full' if self.minimized else 'minimize'}")

    def close(self) -> None:
        self.manager.windows.pop(self.name, None)
        self.card.delete()

    async def refresh(self) -> None:
        ctx = self.manager.ctx
        tables = await run.io_bound(ctx.engine.tables, ctx.sandbox)
        info = next((t for t in tables if t.name.lower() == self.name.lower()), None)
        self.body.clear()
        with self.body:
            if info is None:
                ui.html(error_html(ctx.t("window.missing", table=self.name)), sanitize=False)
                self.meta.text = ""
                return
            quoted = '"' + info.name.replace('"', '""') + '"'
            order = ", ".join(f'"{c.name}"' for c in info.columns if c.pk) or "1"
            data = await run.io_bound(query_sandbox, ctx.engine, ctx.sandbox,
                                      f"SELECT * FROM {quoted} ORDER BY {order}")
            if data.error:
                ui.html(error_html(data.error), sanitize=False)
                return
            data.columns = [_column_header(info, c) for c in data.columns]
            count = info.row_count if info.row_count is not None else len(data.rows)
            self.meta.text = ctx.t("window.rows", n=count)
            ui.html(_with_headers(table_html(data, empty_text=ctx.t("result.empty"),
                                             truncated_text=ctx.t("result.truncated", n=len(data.rows)))),
                    sanitize=False)


def _column_header(info: TableInfo, col: str) -> str:
    c = next((x for x in info.columns if x.name == col), None)
    if c is None:
        return col
    icons = ("🔑" if c.pk else "") + ("🔗" if c.fk else "")
    ref = f" → {c.fk[0]}" if c.fk else ""
    # marker replaced by real HTML in _with_headers (table_html escapes cell text)
    return f"@@{icons} {c.name}|{c.type}{ref}@@"


def _with_headers(table: str) -> str:
    def repl(m: re.Match) -> str:
        name, typ = m.group(1).split("|", 1)
        return (f'<span class="tw-colhead">{name}</span><br>'
                f'<span class="tw-coltype">{typ}</span>')
    return re.sub(r"@@(.*?)@@", repl, table)


class TableWindows:
    def __init__(self, ctx: PageContext):
        self.ctx = ctx
        self.layer = ui.element("div").classes("tw-layer")
        self.windows: dict[str, TableWindow] = {}

    async def open(self, name: str) -> None:
        name = str(name).strip()
        if not name:
            return
        if name in self.windows:
            await self.windows[name].refresh()
            return
        if len(self.windows) >= MAX_WINDOWS:
            oldest = next(iter(self.windows.values()))
            oldest.close()
        n = len(self.windows)
        win = TableWindow(self, name, 340 + 36 * n, 110 + 36 * n)
        self.windows[name] = win
        await win.refresh()

    def refresh_all(self) -> None:
        for win in list(self.windows.values()):
            background_tasks.create(win.refresh())
