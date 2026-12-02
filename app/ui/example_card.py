"""Explanatory example: task -> (source table) -> SQL -> result, with Run and Edit and run."""
from __future__ import annotations

import html

from nicegui import run, ui

from .. import tables
from ..content import markdown
from ..content.model import Topic
from ..db.engine import strip_marks
from ..tables import PreparedExample, TableData
from .boxes import render_boxes, render_markdown
from .context import PageContext
from .result_table import render_table
from .sql_editor import SqlEditor


def task_bar(ctx: PageContext, text: str, label_key: str = "example.task") -> None:
    inner = markdown.render(text).removeprefix("<p>").removesuffix("</p>\n").removesuffix("</p>")
    ui.html(f'<div class="task"><span class="task-label">{html.escape(ctx.t(label_key))}</span>{inner}</div>',
            sanitize=False).classes("w-full")


def _table(ctx: PageContext, data: TableData | None, caption: str | None) -> None:
    if data is None:
        return
    render_table(data, caption, empty_text=ctx.t("result.empty"),
                 truncated_text=ctx.t("result.truncated", n=len(data.rows)),
                 stored_text=ctx.t("example.stored", engine=ctx.t("engine.postgres")))


def render_example(ctx: PageContext, topic: Topic, prep: PreparedExample) -> None:
    ex = prep.example
    with ui.column().classes("example-card w-full gap-1 my-3"):
        if ex.intro:
            render_markdown(ctx.tr(ex.intro))
        task_bar(ctx, ctx.tr(ex.task))
        src_caption = ctx.tr(ex.source.caption) if ex.source and ex.source.caption else ctx.t("example.source")
        res_caption = ctx.tr(ex.result.caption) if ex.result.caption else ctx.t("example.result")
        if ex.expect_error:
            res_caption = ctx.t("example.error_result")
        side = ex.layout == "side-by-side" and prep.source is not None

        if prep.source is not None and not side:
            _table(ctx, prep.source, src_caption)
        ui.html(markdown.sql_block(ex.sql), sanitize=False).classes("w-full")
        if not prep.runnable:
            ui.label(ctx.t("example.not_runnable", engine=ctx.t(f"engine.{ctx.engine.name}"))) \
                .classes("text-sm text-purple-8")
        result_box = ui.row().classes("w-full items-start gap-6") if side else ui.column().classes("w-full gap-1")
        with result_box:
            if side:
                with ui.column().classes("gap-0"):
                    _table(ctx, prep.source, src_caption)
                ui.icon("arrow_forward").classes("text-2xl text-grey-6 self-center")
            result_holder = ui.column().classes("gap-0")
            with result_holder:
                if ex.show_result:
                    _table(ctx, prep.result, res_caption)

        async def rerun() -> None:
            tables.clear_cache()
            fresh = await run.io_bound(tables.prepare_topic, ctx.engine, ctx.engine.pristine(),
                                       Topic(id=topic.id, group=topic.group, title=topic.title, examples=[ex]))
            result_holder.clear()
            with result_holder:
                _table(ctx, fresh[0].result, res_caption)
            ui.notify(ctx.t("example.rerun_done"), type="positive", position="bottom", timeout=1200)

        editor_holder = ui.column().classes("w-full gap-1")
        state = {"editor": None}

        def edit() -> None:
            if state["editor"] is None:
                with editor_holder:
                    ui.label(ctx.t("example.edit_info")).classes("text-xs text-grey-7")
                    state["editor"] = SqlEditor(ctx, strip_marks(ex.sql).strip())
            else:
                editor_holder.clear()
                state["editor"] = None

        with ui.row().classes("gap-2"):
            if prep.runnable and ex.show_result:
                ui.button(ctx.t("example.run"), icon="replay", on_click=rerun).props("dense outline size=sm")
            ui.button(ctx.t("example.edit"), icon="edit", on_click=edit).props("dense outline size=sm")
        if ex.after:
            render_markdown(ctx.tr(ex.after))
        render_boxes(ctx, ex.boxes)
