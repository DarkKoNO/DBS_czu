"""Playground: one page with a SQL and a relational algebra console on the user's sandbox.

The SQL / RA switch only shows the other editor (no page reload), so both texts stay. Next to the
editors is the list of tables and columns; a click inserts a name into the active editor.
"""
from __future__ import annotations

import json

import html

from nicegui import background_tasks, run, ui

from .. import ra
from ..db import datasets
from ..db.engine import dataset_of
from ..ra.from_sql import SqlToRaError, convert
from ..state import AppState
from . import mydb
from .erd import only_dataset
from .layout import fav_star_html, frame
from .ra_editor import RaEditor
from .result_table import error_html
from .schema_panel import schema_html
from .sql_editor import SqlEditor

RA_START = "PAT(PNA='JAMES')[PNA,PID]"
SQL_START = "SELECT *\nFROM movie\nWHERE year < 1940;"
DATASET = {"sql": "cinema", "ra": "hospital"}


async def playground_page(state: AppState, lang: str = "sql") -> None:
    mode = {"value": "ra" if lang == "ra" else "sql"}
    with frame(state, active="playground", crumbs=["Playground"], title="Playground") as ctx:
        ctx.erd_dataset = DATASET[mode["value"]]
        ctx.db_choice = "teaching" if ctx.storage.get("playground_db") == "teaching" else "mine"
        ui.html(f"<h1>{ctx.t('playground.title')}{fav_star_html(ctx, 'playground')}</h1>", sanitize=False)
        with ui.row().classes("items-center gap-4 w-full"):
            toggle = ui.toggle({"sql": ctx.t("playground.mode_sql"), "ra": ctx.t("playground.mode_ra")},
                               value=mode["value"]).props("dense no-caps")
            db_select = ui.select({"mine": ctx.t("db.mine"), "teaching": ctx.t("db.teaching")},
                                  value=ctx.db_choice, label=ctx.t("db.choice")).props("dense outlined")                 .classes("w-56")
            views = {"": ctx.t("db.all_datasets")} | {n: ds.text("title", ctx.lang)
                                                       for n, ds in datasets.load().items()}
            view_select = ui.select(views, value=DATASET[mode["value"]], label=ctx.t("db.dataset"))                 .props("dense outlined").classes("w-40")
            reload_btn = ui.button(ctx.t("mydb.reload"), icon="restart_alt",
                                   on_click=lambda: mydb.reload_dialog(ctx).open())                 .props("outline dense no-caps color=negative")
            reload_btn.set_visibility(ctx.db_choice == "mine")
            erd_btn = ui.button("ERD", icon="schema", on_click=lambda: ctx.windows.open_erd())
            erd_btn.props("dense outline no-caps").tooltip(ctx.t("card.erd_hint"))
        info = ui.label("").classes("text-grey-8")

        with ui.row().classes("w-full no-wrap items-start gap-3 pg-layout"):
            schema = ui.html("", sanitize=False).classes("pg-schema")
            with ui.column().classes("pg-main gap-1"):
                sql_box = ui.column().classes("w-full gap-1")
                with sql_box:
                    sql_editor = SqlEditor(ctx, ctx.storage.get("playground_sql") or SQL_START, height=240)
                ra_box = ui.column().classes("w-full gap-1")
                with ra_box:
                    ra_notes = ui.column().classes("w-full gap-0")       # remarks of "Convert to RA"
                    ra_editor = RaEditor(ctx, ctx.storage.get("playground_ra") or RA_START, height=200)

        async def draw_schema() -> None:
            view = view_select.value or None
            infos = await run.io_bound(ctx.engine.tables, ctx.sandbox)
            note = ""
            if view and not any(dataset_of(t.name) == view for t in infos):
                # e.g. My database holds only Hospital while Cinema is chosen: show what is there
                note = ctx.t("db.view_missing", dataset=view_select.options[view_select.value])
            else:
                infos = only_dataset(infos, view)
            schema.content = schema_html(ctx, infos, first=view, note=note)

        def refresh_view() -> None:
            ctx.erd_dataset = view_select.value or None
            ctx.windows.refresh_erd()
            background_tasks.create(draw_schema())

        def change_db(value: str) -> None:
            ctx.db_choice = value
            ctx.storage["playground_db"] = value
            reload_btn.set_visibility(value == "mine")
            ctx.windows.refresh_all()          # table windows and the data model show the other database
            background_tasks.create(draw_schema())

        db_select.on_value_change(lambda e: change_db(e.value))
        view_select.on_value_change(lambda e: refresh_view())

        def show(value: str, initial: bool = False) -> None:
            mode["value"] = value
            sql_box.set_visibility(value == "sql")
            ra_box.set_visibility(value == "ra")
            info.text = ctx.t("playground.ra_info" if value == "ra" else "playground.info")
            if not initial:             # keep the mode in the address (reload / bookmark)
                url = "/playground?lang=ra" if value == "ra" else "/playground"
                ui.run_javascript(f"history.replaceState(null, '', {json.dumps(url)})")
            if view_select.value != DATASET[value]:
                view_select.value = DATASET[value]      # fires refresh_view()
            else:
                refresh_view()

        toggle.on_value_change(lambda e: show(e.value))

        def open_in_sql(sql: str) -> None:
            sql_editor.set_value(sql + ";")
            toggle.value = "sql"            # fires show("sql")

        ra_editor.open_sql = open_in_sql

        async def to_ra() -> None:
            """SQL -> relational algebra: the result opens in the RA editor and runs there."""
            sql = sql_editor.value
            try:
                schema = await run.io_bound(ra.schema, ctx.engine, ctx.sandbox)
                conv = convert(sql, schema)
            except SqlToRaError as e:
                sql_editor.output.clear()
                with sql_editor.output:
                    ui.html(error_html(f"{ctx.t('sql2ra.cannot')}\n{e.message(ctx.t)}"), sanitize=False)
                return
            ra_editor.set_value(conv.ra)
            ctx.storage["playground_ra"] = conv.ra
            ra_notes.clear()
            with ra_notes:
                lines = [ctx.t("sql2ra.converted")] + [ctx.t(k) for k in conv.notes]
                ui.html('<div class="sql2ra-note">' + "<br>".join(html.escape(x) for x in lines) + "</div>",
                        sanitize=False)
            toggle.value = "ra"             # fires show("ra")
            await ra_editor.run()

        with sql_editor.buttons:
            ui.button(ctx.t("sql2ra.button"), icon="swap_horiz", on_click=to_ra).props("dense outline no-caps")                 .tooltip(ctx.t("sql2ra.button_hint"))
        sql_editor.after_run = lambda results, error: ctx.storage.__setitem__("playground_sql", sql_editor.value)
        ra_editor.after_run = lambda results, error: ctx.storage.__setitem__("playground_ra", ra_editor.value)
        ctx.on_change(lambda: background_tasks.create(draw_schema()))
        show(mode["value"], initial=True)
