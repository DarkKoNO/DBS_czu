"""Playground: free SQL console on the user's sandbox."""
from __future__ import annotations

from nicegui import background_tasks, run, ui

from ..content import markdown
from ..state import AppState
from .erd import render_erd
from .layout import frame
from .sql_editor import SqlEditor


async def playground_page(state: AppState) -> None:
    with frame(state, active="playground", crumbs=["Playground"], title="Playground") as ctx:
        ui.html(f"<h1>{ctx.t('playground.title')}</h1>", sanitize=False)
        ui.label(ctx.t("playground.info")).classes("text-grey-8")
        chips = ui.row().classes("gap-1 items-center")

        async def draw_chips() -> None:
            infos = await run.io_bound(ctx.engine.tables, ctx.sandbox)
            chips.clear()
            with chips:
                ui.label(ctx.t("playground.tables")).classes("text-sm text-grey-7")
                for t in infos:
                    ui.html(markdown.table_chip(t.name), sanitize=False)

        await draw_chips()
        ctx.on_change(lambda: background_tasks.create(draw_chips()))
        render_erd(ctx, [])
        start = ctx.storage.get("playground_sql") or "SELECT *\nFROM movie\nWHERE year < 1940;"
        editor = SqlEditor(ctx, start, height=220)

        def remember(results, error) -> None:
            ctx.storage["playground_sql"] = editor.value

        editor.after_run = remember
