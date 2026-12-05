"""Floating, draggable, resizable windows: tables with their current data, and the data model (ERD).

Several windows can be open at once. The browser moves and resizes them (theme.JS) and reports the new
geometry back (event 'tw_moved'), so that the server's copy of the style stays the same as the page.
Without that, opening another window re-rendered the layer and every window jumped back to the place
where it had first opened.
"""
from __future__ import annotations

import re

from nicegui import background_tasks, run, ui

from ..db.engine import TableInfo
from ..tables import query_sandbox
from .context import PageContext
from .result_table import error_html, table_html

MAX_WINDOWS = 8
ERD_KEY = "@erd"


class FloatWindow:
    """A window frame: header (icon, title, meta, buttons) and a resizable body."""

    icon = "web_asset"
    body_width = 520
    body_class = ""
    storage_key: str | None = None      # app.storage.user key: the geometry is kept across pages and reloads

    def __init__(self, manager: "TableWindows", key: str, title: str, x: int, y: int):
        self.manager = manager
        self.key = key
        ctx = manager.ctx
        self.x, self.y, self.z = x, y, manager.next_z()
        self.w: int | None = None
        self.h: int | None = None
        saved = ctx.storage.get(self.storage_key) if self.storage_key else None
        if isinstance(saved, dict):
            try:
                self.x, self.y = int(saved["x"]), int(saved["y"])
                self.w, self.h = (int(saved.get("w") or 0) or None), (int(saved.get("h") or 0) or None)
            except (KeyError, TypeError, ValueError):
                pass
        with manager.layer:
            self.card = ui.card().classes("tw-window")
        self._apply_style()
        with self.card:
            with ui.row().classes("tw-header w-full items-center gap-1 no-wrap"):
                ui.icon(self.icon).classes("text-base")
                self.title = ui.label(title).classes("font-bold font-mono ellipsis")
                self.meta = ui.label("").classes("text-xs opacity-80 whitespace-nowrap")
                ui.space()
                ui.button(icon="refresh", on_click=self.refresh).props("flat dense round size=sm color=white") \
                    .tooltip(ctx.t("window.refresh"))
                self.min_btn = ui.button(icon="minimize", on_click=self.toggle) \
                    .props("flat dense round size=sm color=white")
                self.min_btn.tooltip(ctx.t("window.minimize"))
                ui.button(icon="close", on_click=self.close).props("flat dense round size=sm color=white") \
                    .tooltip(ctx.t("window.close"))
            self.body = ui.column().classes(f"tw-body gap-1 {self.body_class}")
        self._apply_body_style()
        self.minimized = False

    # ------------------------------------------------------------------ geometry (kept in sync with the page)
    def _apply_style(self) -> None:
        # min(): a place saved on a bigger screen still leaves the window reachable on a smaller one
        self.card.style(replace=f"left:min({self.x}px, calc(100vw - 120px)); "
                                f"top:min({self.y}px, calc(100vh - 60px)); z-index:{self.z}")

    def _apply_body_style(self) -> None:
        # a fresh window never overflows a small screen; a resized one keeps the size the user chose
        size = f"width:min({self.w or self.body_width}px, calc(100vw - 60px));"
        if self.h:
            size += f" height:{self.h}px; max-height:none;"
        self.body.style(replace=size)

    def moved(self, x: int, y: int, z: int, w: int | None, h: int | None) -> None:
        self.x, self.y, self.z = x, y, z
        self._apply_style()
        if w and h and (w, h) != (self.w, self.h):
            self.w, self.h = w, h
            self._apply_body_style()
        if self.storage_key:
            self.manager.ctx.storage[self.storage_key] = {"x": self.x, "y": self.y, "w": self.w, "h": self.h}

    def front(self) -> None:
        self.z = self.manager.next_z()
        self._apply_style()

    # ------------------------------------------------------------------ actions
    def toggle(self) -> None:
        self.minimized = not self.minimized
        self.body.set_visibility(not self.minimized)
        if self.minimized:
            self.card.classes(add="tw-min")
        else:
            self.card.classes(remove="tw-min")
        self.min_btn.props(f"icon={'open_in_full' if self.minimized else 'minimize'}")

    def close(self) -> None:
        self.manager.windows.pop(self.key, None)
        self.card.delete()

    async def refresh(self) -> None:          # filled in by subclasses
        pass


class TableWindow(FloatWindow):
    icon = "table_chart"

    def __init__(self, manager: "TableWindows", name: str, x: int, y: int):
        self.name = name
        super().__init__(manager, name, name, x, y)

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


class ErdWindow(FloatWindow):
    """The data model of the page's dataset; a click on a table opens its table window."""

    icon = "schema"
    body_width = 780                    # about 30 % bigger than before; the diagram scales with the width
    body_class = "tw-body-erd"
    storage_key = "erd_window"

    def __init__(self, manager: "TableWindows", x: int, y: int):
        super().__init__(manager, ERD_KEY, manager.ctx.t("erd.title"), x, y)

    async def refresh(self) -> None:
        from .erd import ctx_model, erd_html, only_dataset      # erd imports this module's PageContext users
        ctx = self.manager.ctx
        hl = set(ctx.erd_highlight or [])
        self.meta.text = ctx.t("erd.used", tables=", ".join(sorted(hl))) if hl else ""
        tables = only_dataset(await run.io_bound(ctx.engine.tables, ctx.sandbox), ctx.erd_dataset)
        self.body.clear()
        with self.body:
            ui.html(erd_html(ctx_model(ctx, tables, hl, ctx.erd_dataset)), sanitize=False).classes("w-full erd")
            with ui.row().classes("w-full items-center gap-2 no-wrap"):
                ui.label(ctx.t("erd.hint")).classes("text-xs text-grey-7")
                if ctx.can_admin:
                    ui.space()
                    target = f"/erd-editor?ds={ctx.erd_dataset}" if ctx.erd_dataset else "/erd-editor"
                    ui.link(ctx.t("erd.edit_link"), target).classes("text-xs whitespace-nowrap")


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
        self.windows: dict[str, FloatWindow] = {}
        self._z = 3000
        ui.on("tw_moved", self._on_moved)

    def next_z(self) -> int:
        self._z += 1
        return self._z

    def _on_moved(self, e) -> None:
        a = e.args[0] if isinstance(e.args, list) and e.args else e.args
        if not isinstance(a, dict):
            return
        win = next((w for w in self.windows.values() if w.card.html_id == a.get("id")), None)
        if win is None:
            return
        try:
            z = int(a.get("z") or win.z)
            self._z = max(self._z, z)
            win.moved(int(a["x"]), int(a["y"]), z, int(a.get("w") or 0) or None, int(a.get("h") or 0) or None)
        except (KeyError, TypeError, ValueError):
            pass

    def _place(self) -> tuple[int, int]:
        n = len(self.windows)
        return 340 + 36 * (n % 8), 110 + 36 * (n % 8)

    def _make_room(self) -> None:
        if len(self.windows) >= MAX_WINDOWS:
            oldest = next(iter(self.windows.values()))
            oldest.close()

    async def open(self, name: str) -> None:
        name = str(name).strip()
        if not name:
            return
        if name in self.windows:
            win = self.windows[name]
            win.front()
            await win.refresh()
            return
        self._make_room()
        win = TableWindow(self, name, *self._place())
        self.windows[name] = win
        await win.refresh()

    async def open_erd(self) -> None:
        if ERD_KEY in self.windows:
            win = self.windows[ERD_KEY]
            win.front()
            if win.minimized:
                win.toggle()
            await win.refresh()
            return
        self._make_room()
        win = ErdWindow(self, 40, 60)
        self.windows[ERD_KEY] = win
        await win.refresh()

    def refresh_erd(self) -> None:
        if ERD_KEY in self.windows:
            background_tasks.create(self.windows[ERD_KEY].refresh())

    def refresh_all(self) -> None:
        for win in list(self.windows.values()):
            background_tasks.create(win.refresh())
