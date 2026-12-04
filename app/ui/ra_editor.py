"""Relational algebra editor: toolbar with the symbols of the RA Query editor, CodeMirror, Run (Ctrl+Enter),
Translate to SQL, the tables of the steps 'X := …' and the result.

The expression is translated to SQL (app.ra) and the SQL runs on the user's sandbox; RA is read-only,
so every run is rolled back.
"""
from __future__ import annotations

import html
import json
from typing import Awaitable, Callable

from nicegui import run, ui

from .. import ra
from ..content import markdown
from ..db.engine import SQLError, StatementResult
from ..tables import TableData, last_rows
from .context import PageContext
from .result_table import error_html, table_html

# (inserted text, caret offset inside it or None = after it, label, tooltip key); groups as on the DBS portal
TOOLBAR: list[list[tuple[str, int | None, str, str]]] = [
    [("*", None, "*", "natural"), ("<*", None, "<*", "lsemi"), ("*>", None, "*>", "rsemi"),
     ("!<*", None, "!<*", "lanti"), ("!*>", None, "!*>", "ranti")],
    [("[]", 1, "[]", "projection"), ("<]", 1, "<]", "ltheta"), ("[>", 1, "[>", "rtheta"),
     ("!<]", 2, "!<]", "ltheta_anti"), ("![>", 2, "![>", "rtheta_anti")],
    [("∪", None, "∪", "union"), ("∩", None, "∩", "intersect"), ("\\", None, "\\", "except"),
     ("÷", None, "÷", "divide"), ("×", None, "×", "product")],
    [("∨", None, "∨", "or"), ("∧", None, "∧", "and"), ("¬", None, "¬", "not")],
    [("+", None, "+", "arith"), ("-", None, "-", "arith"), ("/", None, "/", "arith"), ("*", None, "*", "arith")],
    [("⊆", None, "⊆", "subset"), ("⊂", None, "⊂", "proper_subset")],
    [("→", None, "→", "rename"), ("->", None, "->", "rename"), ("'", None, "'", "quote")],
    [("'18.3.2012'", None, "18.3.2012", "date")],
    [("{}", 1, "{ }", "braces"), (" := ", None, ":=", "assign")],
]


def toolbar_html(ctx: PageContext, editor_id: int) -> str:
    groups = []
    for group in TOOLBAR:
        buttons = []
        for text, caret, label, tip in group:
            js = f"raInsert({editor_id}, {json.dumps(text)}, {json.dumps(-1 if caret is None else caret)})"
            buttons.append(f'<button type="button" class="ra-tb" title="{html.escape(ctx.t(f"ra.sym.{tip}"), quote=True)}" '
                           f'onmousedown="event.preventDefault()" onclick="{html.escape(js, quote=True)}">'
                           f'{html.escape(label)}</button>')
        groups.append(f'<span class="ra-tb-group">{"".join(buttons)}</span>')
    return f'<div class="ra-toolbar" title="{html.escape(ctx.t("ra.toolbar_hint"), quote=True)}">{"".join(groups)}</div>'


def ra_error_html(ctx: PageContext, err: ra.RAError, src: str) -> str:
    return error_html(err.message(src, ctx.t))


def step_tables(ctx: PageContext, steps: list[tuple[ra.Step, TableData]]) -> None:
    """Tables of the intermediate steps side by side; each caption shows the step itself."""
    with ui.row().classes("w-full items-start gap-4 ra-steps"):
        for step, data in steps:
            with ui.column().classes("gap-0 max-w-full"):
                ui.html(f'<div class="rt-caption ra-step-caption">{markdown.ra_to_html(step.ra)}</div>', sanitize=False)
                if data.error:
                    ui.html(error_html(data.error), sanitize=False)
                else:
                    ui.html(table_html(data, empty_text=ctx.t("result.empty"),
                                       truncated_text=ctx.t("result.truncated", n=len(data.rows))), sanitize=False)


def sql_panel(ctx: PageContext, sql: str, *, opened: bool = False,
              open_sql: Callable[[str], None] | None = None) -> None:
    with ui.expansion(ctx.t("ra.sql_title"), icon="translate", value=opened).classes("w-full ra-sql").props("dense"):
        ui.html(markdown.sql_block(sql), sanitize=False).classes("w-full")

        def to_playground() -> None:
            if open_sql is not None:            # on the playground page: switch to its SQL editor
                open_sql(sql)
                return
            ctx.storage["playground_sql"] = sql + ";"
            ui.navigate.to("/playground")

        ui.button(ctx.t("ra.copy_sql"), icon="terminal", on_click=to_playground).props("dense flat size=sm no-caps")


def _data(res: StatementResult | None) -> TableData:
    if res is None:
        return TableData(message="OK", empty_statement=True)
    return TableData(res.columns or [], res.rows, truncated=res.truncated)


class RaEditor:
    def __init__(self, ctx: PageContext, value: str = "", *, height: int = 150, show_steps: bool = True) -> None:
        self.ctx = ctx
        self.show_steps = show_steps
        theme = "basicDark" if ctx.dark else "basicLight"
        self.toolbar = ui.html("", sanitize=False).classes("w-full")
        self.editor = ui.codemirror(value, theme=theme, line_wrapping=True, keymap={"Mod-Enter": self.run}) \
            .classes("w-full border rounded ra-editor") \
            .style(f"height:{height}px; resize: vertical; overflow: hidden; font-size: 1.02em")
        self.toolbar.content = toolbar_html(ctx, self.editor.id)
        self.buttons = ui.row().classes("items-center gap-2")
        with self.buttons:
            ui.button(ctx.t("ra.run"), icon="play_arrow", on_click=self.run).props("color=primary dense") \
                .tooltip(ctx.t("editor.run_hint"))
            ui.button(ctx.t("ra.translate"), icon="translate", on_click=self.translate_only).props("dense outline")
        self.output = ui.column().classes("w-full gap-1")
        self.after_run: Callable[[list[StatementResult] | None, Exception | None], Awaitable[None] | None] | None = None
        self.open_sql: Callable[[str], None] | None = None      # "Open in SQL" handler (playground)

    @property
    def value(self) -> str:
        return self.editor.value or ""

    def set_value(self, src: str) -> None:
        self.editor.value = src

    async def _translate(self) -> ra.Translation | None:
        src = self.value
        self.output.clear()
        if not src.strip():
            with self.output:
                ui.label(self.ctx.t("editor.empty")).classes("text-grey-7 text-sm")
            return None
        try:
            return await run.io_bound(ra.to_sql, self.ctx.engine, self.ctx.sandbox, src)
        except ra.RAError as e:
            with self.output:
                ui.html(ra_error_html(self.ctx, e, src), sanitize=False)
            await self._after(None, e)
            return None

    async def translate_only(self) -> None:
        tr = await self._translate()
        if tr is not None:
            with self.output:
                sql_panel(self.ctx, tr.sql, opened=True, open_sql=self.open_sql)

    async def run(self) -> None:
        tr = await self._translate()
        if tr is None:
            return
        engine, sandbox = self.ctx.engine, self.ctx.sandbox
        steps: list[tuple[ra.Step, TableData]] = []
        error: SQLError | None = None
        result = None
        try:
            if self.show_steps:
                for step in tr.steps:
                    try:
                        res = await run.io_bound(engine.run, step.sql, sandbox, rollback=True)
                        steps.append((step, _data(last_rows(res))))
                    except SQLError as e:
                        steps.append((step, TableData(error=e.message)))
            result = await run.io_bound(engine.run, tr.sql, sandbox, rollback=True)
        except SQLError as e:
            error = e
        with self.output:
            sql_panel(self.ctx, tr.sql, open_sql=self.open_sql)
            if steps:
                ui.label(self.ctx.t("ra.steps_title")).classes("text-xs text-grey-7")
                step_tables(self.ctx, steps)
            if error is not None:
                ui.html(error_html(f"{self.ctx.t('result.error')}\n{error.message}"), sanitize=False)
            else:
                last = last_rows(result)
                data = _data(last)
                ui.label(f"{self.ctx.t('ra.result')} – {self.ctx.t('result.rows', n=len(data.rows))}") \
                    .classes("text-xs text-grey-7")
                ui.html(table_html(data, empty_text=self.ctx.t("result.empty"),
                                   truncated_text=self.ctx.t("result.truncated", n=len(data.rows))), sanitize=False)
        await self._after(result, error)

    async def _after(self, results, error) -> None:
        if self.after_run:
            res = self.after_run(results, error)
            if res is not None:
                await res
