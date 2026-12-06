"""SQL editor (CodeMirror) + Run (button or Ctrl+Enter) + result area."""
from __future__ import annotations

import html
from typing import Awaitable, Callable

from nicegui import run, ui

from ..db.engine import SQLError, StatementResult, changes_data
from ..tables import TableData, last_rows
from .buttons import st_button
from .context import PageContext
from .copies import get_copy, reset_button
from .result_table import error_html, table_html


class SqlEditor:
    def __init__(self, ctx: PageContext, value: str = "", *, height: int = 150,
                 placeholder_key: str = "editor.placeholder", copy_key: str | None = None,
                 note_key: str = "copies.note") -> None:
        """copy_key: Run works in the user's own lasting copy of the example / exercise (on content pages,
        where the page database is the read-only teaching one); Reset database is shown next to Run."""
        self.ctx = ctx
        self.copy_key = copy_key if ctx.db_choice == "teaching" else None
        language = "PostgreSQL" if ctx.engine.name == "postgres" else "SQLite"
        theme = "basicDark" if ctx.dark else "basicLight"
        self.editor = ui.codemirror(value, language=language, theme=theme, line_wrapping=True,
                                    keymap={"Mod-Enter": self.run}) \
            .classes("w-full border rounded").style(f"height:{height}px; resize: vertical; overflow: hidden; font-size: 0.95em")
        self.buttons = ui.row().classes("items-center gap-2")
        with self.buttons:
            self.run_btn = st_button(ctx.t("editor.run"), "play_arrow", self.run, kind="primary") \
                .tooltip(ctx.t("editor.run_hint"))
            self.reset_btn: ui.button | None = reset_button(ctx, self.copy_key, note_key) \
                if self.copy_key else None
        self.translate_btn: ui.button | None = None          # only the RA editor has it
        self.output = ui.column().classes("w-full gap-1")
        self.after_run: Callable[[list[StatementResult] | None, SQLError | None], Awaitable[None] | None] | None = None

    @property
    def value(self) -> str:
        return self.editor.value or ""

    def set_value(self, sql: str) -> None:
        self.editor.value = sql

    async def run(self) -> None:
        sql = self.value
        self.output.clear()
        if not sql.strip():
            with self.output:
                ui.label(self.ctx.t("editor.empty")).classes("text-grey-7 text-sm")
            return
        sandbox = self.ctx.sandbox
        switched = False
        if self.copy_key:
            before = self.ctx.active_copy
            sandbox = await get_copy(self.ctx, self.copy_key)
            if sandbox is None:                 # the error is already shown
                return
            switched = before is None or before.location != sandbox.location
        results: list[StatementResult] | None = None
        error: SQLError | None = None
        try:
            results = await run.io_bound(self.ctx.engine.run, sql, sandbox)
        except SQLError as e:
            error = e
        done = results if results is not None else (error.results if error else [])
        show_results(self.ctx, self.output, done, error)
        changed = any(changes_data(r.sql) for r in done)
        if changed and sandbox.pristine:        # the teaching database: the change was rolled back
            with self.output:
                ui.label(self.ctx.t("db.readonly_note")).classes("text-xs text-orange-9")
        elif changed or switched:               # table windows show this copy now
            self.ctx.data_changed()
        if self.after_run:
            res = self.after_run(results, error)
            if res is not None:
                await res


def statement_message(ctx: PageContext, r: StatementResult) -> str:
    if r.rowcount >= 0:
        return ctx.t("result.affected", n=r.rowcount)
    return "OK"


def show_results(ctx: PageContext, container: ui.element, results: list[StatementResult],
                 error: SQLError | None) -> None:
    """Messages of non-query statements, the table of the last SELECT, and the error (if any)."""
    with container:
        many = len(results) + (1 if error else 0) > 1
        for i, r in enumerate(results):
            if not r.returns_rows and many:
                ui.html(f'<div class="rt-msg">{i + 1}. {html.escape(_short(r.sql))} – '
                        f'{html.escape(statement_message(ctx, r))}</div>', sanitize=False)
            elif not r.returns_rows:
                ui.html(f'<div class="rt-msg">{html.escape(statement_message(ctx, r))}</div>', sanitize=False)
        last = last_rows(results)
        if last is not None:
            data = TableData(last.columns or [], last.rows, truncated=last.truncated)
            ui.label(ctx.t("result.rows", n=len(last.rows))).classes("text-xs text-grey-7")
            ui.html(table_html(data, empty_text=ctx.t("result.empty"),
                               truncated_text=ctx.t("result.truncated", n=len(last.rows))), sanitize=False)
        if error:
            prefix = ctx.t("result.error_in", n=error.index + 1) if many else ctx.t("result.error")
            if error.timeout:
                ui.html(error_html(f"{prefix}\n{ctx.t('result.timeout', s=ctx.state.config.limits['query_timeout_s'])}"),
                        sanitize=False)
            else:
                ui.html(error_html(f"{prefix}\n{error.message}"), sanitize=False)


def _short(sql: str, n: int = 60) -> str:
    one = " ".join(sql.split())
    return one if len(one) <= n else one[:n - 1] + "…"
