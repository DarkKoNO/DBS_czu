"""Page frame: top bar, left menu, right content column, floating table windows."""
from __future__ import annotations

import html
from contextlib import contextmanager
from typing import Iterator
from urllib.parse import quote

from nicegui import app, ui

from .. import i18n
from ..state import AppState
from .context import PageContext
from .table_window import TableWindows

APP_TITLE = "SQL Trainer"


def _topic_done(ctx: PageContext, topic) -> bool:
    if topic is None or not topic.exercises:
        return False
    solved = ctx.progress.solved_ids()
    return all(ex.id in solved for ex in topic.exercises)


def _menu(ctx: PageContext, active: str | None) -> None:
    show_checks = not ctx.state.config.is_web
    for group in ctx.content.groups:
        is_open = any(it.id == active for it in group.items)
        key = f"menu_open_{group.id}"
        opened = ctx.storage.get(key, True) or is_open
        if len(group.items) == 1 and group.items[0].path:
            it = group.items[0]
            ui.link(ctx.tr(it.title), it.url).classes(
                "menu-item font-medium" + (" active" if it.id == active else "")).style("padding-left:.9em")
            continue
        with ui.expansion(ctx.tr(group.title), value=opened).classes("w-full").props(
                "dense header-class=text-weight-bold expand-separator") as exp:
            exp.on_value_change(lambda e, k=key: ctx.storage.__setitem__(k, e.value))
            for it in group.items:
                classes = "menu-item"
                if it.id == active:
                    classes += " active"
                if it.status == "coming":
                    classes += " coming"
                with ui.link(target=it.url).classes(classes):
                    ui.label(ctx.tr(it.title))
                    if it.status == "coming":
                        ui.html(f'<span class="coming-badge">{html.escape(ctx.t("menu.coming"))}</span>',
                                sanitize=False)
                    elif it.status == "error":
                        ui.icon("error", color="negative").classes("text-sm")
                    if show_checks and _topic_done(ctx, it.topic):
                        ui.html('<span class="menu-check">✓</span>', sanitize=False)


@contextmanager
def frame(state: AppState, active: str | None = None, crumbs: list[str] | None = None,
          title: str | None = None) -> Iterator[PageContext]:
    ctx = PageContext(state)
    ui.page_title(f"{title} – {APP_TITLE}" if title else APP_TITLE)
    ui.dark_mode(ctx.dark)
    ui.add_head_html(f"<style>:root {{ --font-scale: {ctx.font_scale}; }}</style>")
    ui.colors(primary="#1F4E79", secondary="#2E75B6", accent="#C55A11")

    with ui.header(elevated=True).classes("items-center gap-3 px-3 py-1 bg-primary"):
        ui.button(icon="menu", on_click=lambda: drawer.toggle()).props("flat round dense color=white")
        ui.link(APP_TITLE, "/").classes("text-white text-lg font-bold no-underline")
        if crumbs:
            ui.label(" › ".join(crumbs)).classes("text-white opacity-80 text-sm gt-xs ellipsis")
        ctx.header_slot = ui.row().classes("items-center gap-2")   # page-specific buttons (e.g. data model)
        ui.space()
        search = ui.input(placeholder=ctx.t("search.placeholder")).props(
            "dense dark standout clearable input-class=text-white").classes("w-48 gt-xs")
        search.on("keydown.enter", lambda: ui.navigate.to(f"/search?q={quote(search.value or '')}"))
        langs = {lang: lang.upper() for lang in i18n.languages()}

        def set_lang(e) -> None:
            if e.value and e.value != ctx.lang:
                app.storage.user["lang"] = e.value
                ui.navigate.reload()

        ui.toggle(langs, value=ctx.lang, on_change=set_lang).props(
            "dense flat toggle-color=white text-color=grey-4 color=transparent size=sm")
        ui.button(ctx.t("nav.playground"), icon="terminal", on_click=lambda: ui.navigate.to("/playground")) \
            .props("flat dense color=white no-caps")
        ui.button(icon="settings", on_click=lambda: ui.navigate.to("/settings")).props("flat round dense color=white") \
            .tooltip(ctx.t("nav.settings"))

    with ui.left_drawer(value=True, bordered=True).classes("p-1").props("width=290 breakpoint=900") as drawer:
        _menu(ctx, active)

    ctx.windows = TableWindows(ctx)
    ui.on("table_click", lambda e: ctx.windows.open(e.args if isinstance(e.args, str) else
                                                      (e.args[0] if e.args else "")))
    if state.engine_error:
        ui.notify(ctx.t("db.fallback", error=state.engine_error), type="warning", timeout=8000)

    with ui.column().classes("content-col gap-1 px-2 pb-16"):
        yield ctx
