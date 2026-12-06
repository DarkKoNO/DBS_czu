"""Explanatory example: task -> (source table) -> SQL -> result, with Run and Edit and run."""
from __future__ import annotations

import html

from nicegui import run, ui

from .. import tables
from ..copies import example_key
from ..content import markdown
from ..content.model import TableSpec, Topic
from ..db.engine import strip_marks
from ..tables import PreparedExample, TableData
from .buttons import EXAMPLE_ORDER, arrange, set_open, st_button
from .boxes import render_boxes, render_markdown, render_sqlite_diff
from .card_tools import CardTools
from .erd import erd_tables_attr
from .context import PageContext
from .result_table import render_table
from .ra_editor import RaEditor, ra_error_html, sql_panel, step_tables
from .sql_editor import SqlEditor
from .transactions import TwoSessionConsole, render_timeline, steps_sql


def not_runnable_text(ctx: PageContext, engines: list[str] | None, kind: str = "example") -> str:
    """engines: [] = shown only, never run (e.g. DCL needs administrator rights)."""
    if engines == []:
        return ctx.t(f"{kind}.display_only")
    return ctx.t(f"{kind}.not_runnable", engine=ctx.t(f"engine.{ctx.engine.name}"))


def _inline(text: str) -> str:
    return markdown.render(text).strip().removeprefix("<p>").removesuffix("</p>")


def task_bar(ctx: PageContext, text: str) -> None:
    """The task of an example or exercise: small label + text."""
    ui.html(f'<div class="task"><span class="task-label">{html.escape(ctx.t("exercise.task"))}</span>'
            f'<span class="task-text">{_inline(text)}</span></div>', sanitize=False).classes("w-full")


def card_head(badge: str, title_html: str = "") -> ui.row:
    """Header row of an example / exercise card: numbered badge, title; returns the row for extra items."""
    row = ui.row().classes("card-head w-full items-center no-wrap gap-3")
    with row:
        ui.html(f'<span class="card-badge">{html.escape(badge)}</span>', sanitize=False).classes("shrink-0")
        if title_html:
            ui.html(f'<div class="card-title">{title_html}</div>', sanitize=False).classes("min-w-0")
    return row


def _legend(ctx: PageContext, spec: TableSpec | None) -> str | None:
    return _inline(ctx.tr(spec.legend)) if spec is not None and spec.legend else None


def _table(ctx: PageContext, data: TableData | None, caption: str | None, legend: str | None = None) -> None:
    if data is None:
        return
    render_table(data, caption, empty_text=ctx.t("result.empty"),
                 truncated_text=ctx.t("result.truncated", n=len(data.rows)),
                 stored_text=ctx.t("example.stored", engine=ctx.t("engine.postgres")),
                 legend_html=legend if data.styling else None)


def render_example(ctx: PageContext, topic: Topic, prep: PreparedExample, number: int) -> None:
    ex = prep.example
    # the data model highlights the tables of the example while its editor ("Edit and run") is active
    card_props = f'flat bordered data-erd-tables="{erd_tables_attr(ex.sql)}"'
    with ui.card().props(card_props).classes("st-card st-card-example w-full gap-1") as card:
        badge = ctx.t("example.title", n=number)
        if ex.title:
            card_head(badge, html.escape(ctx.tr(ex.title)))
            if ex.intro:
                render_markdown(ctx.tr(ex.intro))
            task_bar(ctx, ctx.tr(ex.task))
        else:
            # without a title the task itself is the heading of the card
            card_head(badge, _inline(ctx.tr(ex.task)))
            if ex.intro:
                render_markdown(ctx.tr(ex.intro))
        render_sqlite_diff(ctx, ex)
        if ex.steps:
            _render_scenario(ctx, topic, prep)
            return
        src_caption = ctx.tr(ex.source.caption) if ex.source and ex.source.caption else ctx.t("example.source")
        res_caption = ctx.tr(ex.result.caption) if ex.result.caption else ctx.t("example.result")
        if ex.expect_error:
            res_caption = ctx.t("example.error_result")
        side = ex.layout == "side-by-side" and prep.source is not None

        src_legend, res_legend = _legend(ctx, ex.source), _legend(ctx, ex.result)
        if prep.source is not None and not side:
            _table(ctx, prep.source, src_caption, src_legend)
        ui.html(markdown.code_block(ex.sql, ex.language), sanitize=False).classes("w-full")
        for v in ex.variants:
            note = f" – {_inline(ctx.tr(v.note))}" if v.note else ""
            ui.html(f'<div class="ra-variant-label">{html.escape(ctx.t("ra.variant"))}{note}</div>',
                    sanitize=False).classes("w-full")
            ui.html(markdown.ra_block(v.ra), sanitize=False).classes("w-full")
        if prep.ra_error is not None:
            err, src = prep.ra_error
            ui.html(ra_error_html(ctx, err, src), sanitize=False)
        if prep.ra_sql:
            sql_panel(ctx, prep.ra_sql)
        if prep.ra_steps:
            ui.label(ctx.t("ra.steps_title")).classes("text-xs text-grey-7")
            step_tables(ctx, prep.ra_steps)
        if not prep.runnable and ex.engines != ["sqlite"]:      # SQLite only: render_sqlite_diff says it
            ui.label(not_runnable_text(ctx, ex.engines)).classes("text-sm text-purple-8")
        result_box = ui.row().classes("w-full items-start gap-6") if side else ui.column().classes("w-full gap-1")
        with result_box:
            if side:
                with ui.column().classes("gap-0"):
                    _table(ctx, prep.source, src_caption, src_legend)
                ui.icon("arrow_forward").classes("text-2xl text-grey-6 self-center")
            result_holder = ui.column().classes("gap-0")
            with result_holder:
                if ex.show_result:
                    _table(ctx, prep.result, res_caption, res_legend)

        async def rerun() -> None:
            tables.clear_cache()
            fresh = await run.io_bound(tables.prepare_topic, ctx.engine, ctx.engine.pristine(),
                                       Topic(id=topic.id, group=topic.group, title=topic.title, examples=[ex]))
            result_holder.clear()
            with result_holder:
                _table(ctx, fresh[0].result, res_caption, res_legend)
            ui.notify(ctx.t("example.rerun_done"), type="positive", position="bottom", timeout=1200)

        editor_holder = ui.column().classes("w-full gap-1")
        state = {"editor": None}
        btns: dict = {}

        def edit() -> None:
            if "edit" in btns:
                set_open(btns["edit"], state["editor"] is None, ctx.t("example.edit_close"))
            if state["editor"] is None:
                with editor_holder:
                    ui.label(ctx.t("example.edit_info")).classes("text-xs text-grey-7")
                    if ex.language == "ra":
                        state["editor"] = RaEditor(ctx, ex.sql.strip())
                    else:
                        state["editor"] = SqlEditor(ctx, strip_marks(ex.sql).strip(),
                                                    copy_key=example_key(topic.id, ex.id))
            else:
                editor_holder.clear()
                state["editor"] = None

        with ui.row().classes("gap-2") as button_row:
            if prep.runnable and ex.show_result:
                btns["rerun"] = st_button(ctx.t("example.run"), "replay", rerun)
            if ex.engines != []:            # display-only examples (DCL …) cannot run anywhere on this site
                btns["edit"] = st_button(ctx.t("example.edit"), "edit", edit)
            # Tables opens the editor too (a click in the list inserts a name into it)
            tools = CardTools(ctx, card, ex.sql,
                              copy_key=example_key(topic.id, ex.id) if ex.language != "ra" else None,
                              before_tables=(lambda: edit() if state["editor"] is None else None)
                              if ex.engines != [] else None)
            btns.update(tools.buttons())
        arrange(button_row, btns, EXAMPLE_ORDER)
        if ex.after:
            render_markdown(ctx.tr(ex.after))
        render_boxes(ctx, ex.boxes)


def _render_scenario(ctx: PageContext, topic: Topic, prep: PreparedExample) -> None:
    """Transaction scenario: timeline of sessions A / B (computed with two real connections) + live console."""
    ex = prep.example
    if prep.timeline is not None:
        render_timeline(ctx, prep.timeline)
    else:
        ui.label(ctx.t("example.not_runnable", engine=ctx.t(f"engine.{ctx.engine.name}")))             .classes("text-sm text-purple-8")
    holder = ui.column().classes("w-full gap-1")
    state = {"open": False}

    def toggle() -> None:
        holder.clear()
        if not state["open"]:
            with holder:
                TwoSessionConsole(ctx, example_key(topic.id, ex.id), steps_sql(ex.steps, "A"),
                                  steps_sql(ex.steps, "B"))
        state["open"] = not state["open"]

    st_button(ctx.t("tx.try"), "splitscreen", toggle)
    if ex.after:
        render_markdown(ctx.tr(ex.after))
    render_boxes(ctx, ex.boxes)
