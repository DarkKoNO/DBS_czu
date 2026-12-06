"""The user's own lasting copy of an example / exercise in the UI: get it on Run, "Reset data", the note.

The copy is made lazily on the first Run (whoever only reads makes nothing) through the Engine interface
(engine.example_copy). Errors are technical errors with their own codes (app/errors.py).
"""
from __future__ import annotations

from typing import Callable

from nicegui import run, ui

from ..db.engine import Sandbox
from ..errors import notify_error
from .buttons import st_button
from .context import PageContext


def _locked(e: BaseException) -> bool:
    """A database file held by another program (OneDrive, antivirus) even after the retries."""
    return isinstance(e, PermissionError) or getattr(e, "winerror", None) in (5, 32)


def _report(ctx: PageContext, e: Exception, failed: Callable[[], None]) -> None:
    if _locked(e):
        notify_error(ctx, "E6003", "copies.locked", error=str(e))
    else:
        failed()


async def get_copy(ctx: PageContext, key: str) -> Sandbox | None:
    """The copy to run SQL in (made now if it does not exist); None after an error (already shown)."""
    try:
        copy = await run.io_bound(ctx.example_copy, key)
    except Exception as e:
        _report(ctx, e, lambda: notify_error(ctx, "E6001", "copies.create_failed", error=str(e)))
        return None
    ctx.active_copy = copy
    return copy


async def reset_copy(ctx: PageContext, key: str) -> bool:
    """Reset data: the copy gets the original data again (nothing to do if it does not exist yet)."""
    try:
        copy = await run.io_bound(ctx.example_copy, key, create=False)
        if copy is not None:
            await run.io_bound(ctx.engine.reset_copy, copy)
    except Exception as e:
        _report(ctx, e, lambda: notify_error(ctx, "E6002", "copies.reset_failed", error=str(e)))
        return False
    if copy is not None:
        ctx.active_copy = copy
        ctx.data_changed()
    ui.notify(ctx.t("copies.reset_done"), type="positive", position="bottom", timeout=1500)
    return True


def copy_note(ctx: PageContext, key: str, text_key: str = "copies.note",
              before_reset: Callable[[], None] | None = None) -> ui.row:
    """Under an editor: "You work in your own copy – changes stay" + Reset data."""
    row = ui.row().classes("items-center gap-2 copy-note")
    with row:
        ui.icon("sym_o_inventory_2").classes("text-base text-grey-7")
        ui.label(ctx.t(text_key)).classes("text-xs text-grey-7")

        async def do_reset() -> None:
            if before_reset:
                before_reset()
            await reset_copy(ctx, key)

        st_button(ctx.t("copies.reset"), "restore", do_reset, kind="flat").tooltip(ctx.t("copies.reset_hint"))
    return row
