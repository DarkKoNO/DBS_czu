"""The user's own database ("Moje databáze"): wipe it and load sample datasets (structure, or structure + data)."""
from __future__ import annotations

from typing import Callable

from nicegui import run, ui

from ..db import datasets
from ..errors import notify_error
from .context import PageContext


def reload_dialog(ctx: PageContext, on_done: Callable[[], None] | None = None) -> ui.dialog:
    """Dialog: choose datasets (none = an empty database) and whether to load the data too."""
    all_sets = datasets.load()
    with ui.dialog() as dialog, ui.card().classes("w-[30rem] max-w-full"):
        ui.label(ctx.t("mydb.reload_title")).classes("text-lg font-medium")
        ui.label(ctx.t("mydb.reload_info")).classes("text-sm text-grey-8")
        checks = {}
        with ui.column().classes("gap-0"):
            for name, ds in all_sets.items():
                checks[name] = ui.checkbox(f"{ds.text('title', ctx.lang)} – {ds.text('description', ctx.lang)}",
                                           value=True)
        mode = ui.radio({"data": ctx.t("mydb.with_data"), "structure": ctx.t("mydb.structure_only")},
                        value="data").props("inline dense")
        ui.label(ctx.t("mydb.warning")).classes("text-sm text-negative")

        async def go() -> None:
            chosen = [n for n, cb in checks.items() if cb.value]
            try:
                await run.io_bound(ctx.engine.load_datasets, ctx.my_db, chosen, mode.value == "data")
            except Exception as e:                         # shown to the user
                notify_error(ctx, "E1001", "mydb.failed", error=str(e))
                return
            dialog.close()
            from .. import ra
            ra.clear_cache()
            ctx.data_changed()
            names = ", ".join(all_sets[n].text("title", ctx.lang) for n in chosen) or ctx.t("mydb.empty")
            ui.notify(ctx.t("mydb.done", datasets=names), type="positive")
            if on_done:
                on_done()

        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(ctx.t("common.cancel"), on_click=dialog.close).props("flat no-caps")
            ui.button(ctx.t("mydb.reload_go"), icon="restart_alt", on_click=go).props("color=negative no-caps")
    return dialog


def summary(ctx: PageContext, tables) -> str:
    """'Kino (10 tabulek), Nemocnice (3), vlastní: 2' – what the user's database contains now."""
    present = {t.name.lower() for t in tables}
    parts = []
    for name, ds in datasets.load().items():
        n = sum(1 for t in ds.tables if t in present)
        if n:
            parts.append(f"{ds.text('title', ctx.lang)} ({n}/{len(ds.tables)})")
    known = {t for ds in datasets.load().values() for t in ds.tables}
    own = [t.name for t in tables if t.name.lower() not in known]
    if own:
        parts.append(ctx.t("mydb.own", n=len(own)))
    return ", ".join(parts) or ctx.t("mydb.empty")
