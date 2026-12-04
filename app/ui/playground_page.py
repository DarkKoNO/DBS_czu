"""Playground: one page with a SQL and a relational algebra console on the user's sandbox.

The SQL / RA switch only shows the other editor (no page reload), so both texts stay. Next to the
editors is the list of tables and columns; a click inserts a name into the active editor.
"""
from __future__ import annotations

import json

from nicegui import background_tasks, run, ui

from ..state import AppState
from .layout import frame
from .ra_editor import RaEditor
from .schema_panel import schema_html
from .sql_editor import SqlEditor

RA_START = "PAT(PNA='JAMES')[PNA,PID]"
SQL_START = "SELECT *\nFROM movie\nWHERE year < 1940;"
DATASET = {"sql": "cinema", "ra": "hospital"}


async def playground_page(state: AppState, lang: str = "sql") -> None:
    mode = {"value": "ra" if lang == "ra" else "sql"}
    with frame(state, active="playground", crumbs=["Playground"], title="Playground") as ctx:
        ctx.erd_dataset = DATASET[mode["value"]]
        ui.html(f"<h1>{ctx.t('playground.title')}</h1>", sanitize=False)
        toggle = ui.toggle({"sql": ctx.t("playground.mode_sql"), "ra": ctx.t("playground.mode_ra")},
                           value=mode["value"]).props("dense no-caps")
        info = ui.label("").classes("text-grey-8")

        with ui.row().classes("w-full no-wrap items-start gap-3 pg-layout"):
            schema = ui.html("", sanitize=False).classes("pg-schema")
            with ui.column().classes("pg-main gap-1"):
                sql_box = ui.column().classes("w-full gap-1")
                with sql_box:
                    sql_editor = SqlEditor(ctx, ctx.storage.get("playground_sql") or SQL_START, height=240)
                ra_box = ui.column().classes("w-full gap-1")
                with ra_box:
                    ra_editor = RaEditor(ctx, ctx.storage.get("playground_ra") or RA_START, height=200)

        async def draw_schema() -> None:
            infos = await run.io_bound(ctx.engine.tables, ctx.sandbox)
            schema.content = schema_html(ctx, infos, first=DATASET[mode["value"]])

        def show(value: str, initial: bool = False) -> None:
            mode["value"] = value
            sql_box.set_visibility(value == "sql")
            ra_box.set_visibility(value == "ra")
            info.text = ctx.t("playground.ra_info" if value == "ra" else "playground.info")
            if not initial:             # keep the mode in the address (reload / bookmark)
                url = "/playground?lang=ra" if value == "ra" else "/playground"
                ui.run_javascript(f"history.replaceState(null, '', {json.dumps(url)})")
            ctx.erd_dataset = DATASET[value]
            ctx.windows.refresh_erd()
            background_tasks.create(draw_schema())

        toggle.on_value_change(lambda e: show(e.value))

        def open_in_sql(sql: str) -> None:
            sql_editor.set_value(sql + ";")
            toggle.value = "sql"            # fires show("sql")

        ra_editor.open_sql = open_in_sql
        sql_editor.after_run = lambda results, error: ctx.storage.__setitem__("playground_sql", sql_editor.value)
        ra_editor.after_run = lambda results, error: ctx.storage.__setitem__("playground_ra", ra_editor.value)
        ctx.on_change(lambda: background_tasks.create(draw_schema()))
        show(mode["value"], initial=True)
