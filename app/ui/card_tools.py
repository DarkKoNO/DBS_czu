"""Buttons "Tables" and "ERD" of an example / exercise card.

Tables: a column with the list of tables and columns on the left side of the card (the content of the card
moves to the right); a click on a name inserts it into the editor of the same card (theme.JS stInsertName).
ERD: the floating data model window with the tables of the card highlighted.
"""
from __future__ import annotations

import json
from typing import Callable

from nicegui import run, ui

from ..db.engine import dataset_of
from .buttons import set_open, st_button
from .context import PageContext
from .erd import only_dataset, tables_in
from .schema_panel import schema_html


class CardTools:
    def __init__(self, ctx: PageContext, card: ui.card, sql: str, *, keep_first: int = 1,
                 before_tables: Callable[[], None] | None = None, copy_key: str | None = None):
        """card: the card element (its children after the first keep_first ones move into the right column);
        sql: the SQL / RA of the card (its tables are highlighted, its dataset is listed)."""
        self.ctx = ctx
        self.card = card
        self.keep_first = keep_first
        self.tables = tables_in(sql)
        self.dataset = next((d for d in (dataset_of(t) for t in self.tables) if d), None) or ctx.erd_dataset
        self.before_tables = before_tables
        self.copy_key = copy_key if ctx.db_choice == "teaching" else None    # the list shows the copy if made
        self.side = None
        self.main = None

    def buttons(self) -> dict[str, ui.button]:
        """The two buttons (in the current container, e.g. next to Run), by key for buttons.arrange()."""
        ctx = self.ctx
        self.tables_btn = st_button(ctx.t("card.tables"), "list", self.toggle_tables) \
            .tooltip(ctx.t("card.tables_hint"))
        erd_btn = st_button(ctx.t("card.erd"), "account_tree", self.open_erd).tooltip(ctx.t("card.erd_hint"))
        return {"tables": self.tables_btn, "erd": erd_btn}

    def _layout(self) -> None:
        """Split the card into the side column and the main column (on the first use only)."""
        if self.main is not None:
            return
        children = list(self.card.default_slot.children)[self.keep_first:]
        with self.card:
            row = ui.row().classes("w-full no-wrap items-start gap-3 card-layout")
        with row:
            self.side = ui.html("", sanitize=False).classes("card-schema")
            self.side.set_visibility(False)
            self.main = ui.column().classes("card-main gap-1")
        for child in children:
            child.move(self.main)

    async def toggle_tables(self) -> None:
        self._layout()
        if self.side.visible:
            self.side.set_visibility(False)
            set_open(self.tables_btn, False, self.ctx.t("card.tables_close"))
            return
        if self.before_tables:
            self.before_tables()           # e.g. open the editor of an example
        db = self.ctx.sandbox
        if self.copy_key:
            try:
                db = await run.io_bound(self.ctx.example_copy, self.copy_key, create=False) or db
            except Exception:           # the list of the teaching database is good enough
                pass
        infos = await run.io_bound(self.ctx.engine.tables, db)
        self.side.content = schema_html(self.ctx, only_dataset(infos, self.dataset), first=self.dataset)
        self.side.set_visibility(True)
        set_open(self.tables_btn, True, self.ctx.t("card.tables_close"))

    async def open_erd(self) -> None:
        ctx = self.ctx
        ctx.erd_dataset = self.dataset
        ui.run_javascript(f"window.stErdSetActive && stErdSetActive({json.dumps(self.tables)})")
        await ctx.windows.open_erd()
