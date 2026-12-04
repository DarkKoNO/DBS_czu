"""Playground: free SQL or relational algebra console on the user's sandbox."""
from __future__ import annotations

from nicegui import background_tasks, run, ui

from ..content import markdown
from ..db.engine import dataset_of
from ..state import AppState
from .erd import render_erd
from .layout import frame
from .ra_editor import RaEditor
from .sql_editor import SqlEditor

RA_START = "PAT(PNA='JAMES')[PNA,PID]"
SQL_START = "SELECT *\nFROM movie\nWHERE year < 1940;"


async def playground_page(state: AppState, lang: str = "sql") -> None:
    is_ra = lang == "ra"
    active = "ra-playground" if is_ra else "playground"
    with frame(state, active=active, crumbs=["Playground"], title="Playground") as ctx:
        ui.html(f"<h1>{ctx.t('playground.ra_title' if is_ra else 'playground.title')}</h1>", sanitize=False)
        ui.toggle({"sql": ctx.t("playground.mode_sql"), "ra": ctx.t("playground.mode_ra")}, value=lang,
                  on_change=lambda e: ui.navigate.to("/playground?lang=ra" if e.value == "ra" else "/playground"))             .props("dense no-caps")
        ui.label(ctx.t("playground.ra_info" if is_ra else "playground.info")).classes("text-grey-8")
        chips = ui.row().classes("gap-1 items-center")
        dataset = "hospital" if is_ra else "cinema"

        async def draw_chips() -> None:
            infos = await run.io_bound(ctx.engine.tables, ctx.sandbox)
            chips.clear()
            with chips:
                ui.label(ctx.t("playground.tables")).classes("text-sm text-grey-7")
                # the tables of this mode's dataset first, then the rest (RA works over every table)
                infos.sort(key=lambda t: (dataset_of(t.name) not in (dataset, None), t.name))
                for t in infos:
                    ui.html(markdown.table_chip(t.name), sanitize=False)

        await draw_chips()
        ctx.on_change(lambda: background_tasks.create(draw_chips()))
        render_erd(ctx, [], dataset=dataset)
        key = "playground_ra" if is_ra else "playground_sql"
        if is_ra:
            editor = RaEditor(ctx, ctx.storage.get(key) or RA_START, height=200)
        else:
            editor = SqlEditor(ctx, ctx.storage.get(key) or SQL_START, height=220)

        def remember(results, error) -> None:
            ctx.storage[key] = editor.value

        editor.after_run = remember
