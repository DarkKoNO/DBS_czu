"""A topic page: ERD, theory, More detail, boxes, examples, exercises."""
from __future__ import annotations

import html

from nicegui import run, ui

from .. import tables
from ..state import AppState
from .boxes import render_boxes, render_markdown
from .erd import render_erd
from .example_card import render_example
from .exercise_card import render_exercise
from .layout import frame


async def topic_page(state: AppState, topic_id: str) -> None:
    found = state.content.item(topic_id)
    if found is None:
        with frame(state, crumbs=["?"]) as ctx:
            ui.label(ctx.t("topic.not_found", id=topic_id)).classes("text-lg text-negative")
        return
    group, item = found
    topic = item.topic
    title = item.title if topic is None else topic.title
    with frame(state, active=topic_id, crumbs=[_tr(state, group.title), _tr(state, item.title)],
               title=_tr(state, title)) as ctx:
        ui.html(f"<h1>{html.escape(ctx.tr(title))}</h1>", sanitize=False)
        if topic is None:
            with ui.card().props("flat bordered").classes("w-full"):
                ui.label(ctx.t("topic.coming")).classes("text-lg")
                ui.label(ctx.t("topic.coming_info")).classes("text-grey-7")
            return
        if topic.errors:
            with ui.card().props("flat bordered").classes("w-full bg-red-1"):
                ui.label(ctx.t("topic.content_error", file=topic.file.name if topic.file else "")) \
                    .classes("text-negative font-bold")
                for e in topic.errors:
                    ui.label("• " + e).classes("text-sm font-mono")
            return
        if topic.lecture:
            ui.label(ctx.t("topic.lecture", ref=topic.lecture)).classes("text-xs text-grey-7")
        if topic.show_erd:
            render_erd(ctx, topic.tables, expanded=topic.erd_expanded)
        if topic.theory:
            render_markdown(ctx.tr(topic.theory))
        if topic.more:
            with ui.expansion(ctx.t("topic.more"), icon="expand_more").classes("w-full").props("dense"):
                render_markdown(ctx.tr(topic.more))
        render_boxes(ctx, topic.boxes)

        if topic.examples:
            ui.label(ctx.t("topic.examples")).classes("section-title")
            holder = ui.column().classes("w-full gap-0")
            with holder:
                ui.spinner(size="lg")
            prepared = await run.io_bound(tables.prepare_topic, ctx.engine, ctx.engine.pristine(), topic)
            holder.clear()
            with holder:
                for prep in prepared:
                    render_example(ctx, topic, prep)
        if topic.after:
            render_markdown(ctx.tr(topic.after))
        if topic.exercises:
            ui.label(ctx.t("topic.exercises")).classes("section-title")
            ui.label(ctx.t("topic.exercises_info")).classes("text-sm text-grey-7")
            for i, ex in enumerate(topic.exercises, 1):
                render_exercise(ctx, ex, str(i), on_solved=lambda: ui.notify("✓", type="positive"))


def _tr(state: AppState, text) -> str:
    from nicegui import app
    from ..content.model import tr
    lang = app.storage.user.get("lang") or state.config.ui.get("default_language", "cs")
    return tr(text, lang)
