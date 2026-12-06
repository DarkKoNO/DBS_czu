"""Layout editor of the data model (administrators; local mode: always).

The administrator arranges the tables of a sample dataset and saves the result as the default layout that
every user sees (users can still move tables for themselves and go back with ↺).

Local mode writes app/db/datasets/<name>/erd_layout.yaml (part of the repository: commit it to get it to the
server). Web mode writes data/erd_layouts/<name>.yaml (the data volume; the files of the image are replaced
by every update).
"""
from __future__ import annotations

from nicegui import run, ui

from ..db import datasets
from ..errors import notify_error
from ..state import AppState
from .erd import erd_html, erd_model, only_dataset
from .layout import frame
from .settings_page import section


async def erd_editor_page(state: AppState, ds_name: str = "") -> None:
    all_sets = datasets.load()
    if ds_name not in all_sets:
        ds_name = next(iter(all_sets), "")
    with frame(state, active="settings", title_key="erd_editor.title") as ctx:
        lang = ctx.lang
        ui.html(f"<h1>{ctx.t('erd_editor.title')}</h1>", sanitize=False)
        ui.markdown(ctx.t("erd_editor.info_web" if ctx.layouts_in_data else "erd_editor.info_local")).classes("text-sm")
        if not all_sets:
            ui.label(ctx.t("erd_editor.no_datasets"))
            return

        with ui.row().classes("items-center gap-2 w-full"):
            select = ui.select({n: ds.text("title", lang) for n, ds in all_sets.items()}, value=ds_name,
                               label=ctx.t("db.dataset")).props("dense outlined").classes("w-48")
            auto_btn = ui.button(ctx.t("erd_editor.auto"), icon="auto_fix_high").props("outline no-caps")
            revert_btn = ui.button(ctx.t("erd_editor.revert"), icon="undo").props("outline no-caps")
            ui.space()
            save_btn = ui.button(ctx.t("erd_editor.save"), icon="save").props("unelevated no-caps")
        status = ui.label("").classes("text-sm text-grey-8")
        holder = ui.column().classes("w-full erd-editor")
        host_id = holder.html_id                  # erd.js finds the diagram inside this element

        async def draw() -> None:
            ds = all_sets[select.value]
            tables = [t for t in only_dataset(await run.io_bound(ctx.engine.tables, ctx.engine.pristine()), ds.name)
                      if t.name in ds.tables]
            model = erd_model(tables, key="edit:" + ds.name, mode="edit")
            has_layout = bool(ds.layout())
            status.text = ctx.t("erd_editor.saved_layout" if has_layout else "erd_editor.no_layout",
                                path=str(ds.layout_path(ctx.layouts_in_data) if has_layout else ""))
            holder.clear()
            with holder:
                ui.html(erd_html(model), sanitize=False).classes("w-full")

        async def auto() -> None:
            await ui.run_javascript(f"stErdAuto('{host_id}')", timeout=20)
            status.text = ctx.t("erd_editor.auto_done")

        async def save() -> None:
            pos = await ui.run_javascript(f"stErdGetPos('{host_id}')", timeout=10)
            if not pos:
                ui.notify(ctx.t("erd_editor.nothing"), type="warning")
                return
            try:
                path = await run.io_bound(all_sets[select.value].save_layout, pos, ctx.layouts_in_data)
            except OSError as e:                         # e.g. a read-only folder
                notify_error(ctx, "E5001", "erd_editor.save_failed", error=str(e))
                return
            ui.notify(ctx.t("erd_editor.saved", path=str(path)), type="positive", multi_line=True)
            status.text = ctx.t("erd_editor.saved_layout", path=str(path))

        auto_btn.on_click(auto)
        revert_btn.on_click(draw)
        save_btn.on_click(save)
        select.on_value_change(lambda e: draw())
        await draw()

        with section(ctx.t("erd_editor.help_title")):
            ui.markdown(ctx.t("erd_editor.help")).classes("text-sm")
