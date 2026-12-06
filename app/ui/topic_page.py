"""A topic page: ERD, theory, More detail, boxes, examples, exercises."""
from __future__ import annotations

import html

from nicegui import run, ui

from .. import tables
from ..content import markdown
from ..state import AppState
from .boxes import render_boxes, render_markdown
from .erd import render_erd
from .example_card import render_example
from .exercise_card import render_exercise
from ..errors import contact_text
from .layout import fav_star_html, frame


async def topic_page(state: AppState, topic_id: str) -> None:
    found = state.content.item(topic_id)
    if found is None:
        with frame(state, crumbs=["?"]) as ctx:
            ui.label(ctx.t("topic.not_found", id=topic_id)).classes("text-lg text-negative")
        return
    group, item = found
    topic = item.topic
    title = item.title if topic is None else topic.title
    section = state.content.section_of(group)
    crumbs = ([_tr(state, section.title)] if section and section.title else []) +         [_tr(state, group.title), _tr(state, item.title)]
    with frame(state, active=topic_id, crumbs=crumbs, title=_tr(state, title)) as ctx:
        ui.html(f"<h1>{html.escape(ctx.tr(title))}{fav_star_html(ctx, topic_id)}</h1>", sanitize=False)
        if topic is None:
            with ui.card().props("flat bordered").classes("w-full"):
                ui.label(ctx.t("topic.coming")).classes("text-lg")
                ui.label(ctx.t("topic.coming_info")).classes("text-grey-7")
            return
        if topic.errors:
            code = "E4001"
            with ui.card().props("flat bordered").classes("w-full bg-red-1"):
                ui.label(f"[{code}] " + ctx.t("topic.content_error", file=topic.file.name if topic.file else "")) \
                    .classes("text-negative font-bold")
                for e in topic.errors:
                    ui.label("• " + e).classes("text-sm font-mono")
                ui.label(contact_text(ctx.t, code, ctx.support_email)).classes("text-sm text-grey-8")
            return
        if topic.lecture:
            ui.label(ctx.t("topic.lecture", ref=topic.lecture)).classes("page-subtitle")
        ctx.erd_dataset = topic.dataset
        # the data model is opened from each example / exercise (button ERD); the panel stays only on the pages
        # about the database itself (erd_expanded: true)
        if topic.show_erd and topic.erd_expanded:
            render_erd(ctx, expanded=topic.erd_expanded, dataset=topic.dataset)
        if topic.overview:
            render_overview(ctx, topic.overview)
        if topic.theory:
            render_markdown(ctx.tr(topic.theory))
        if topic.more:
            with ui.expansion(ctx.t("topic.more"), icon="expand_more").classes("w-full").props("dense"):
                render_markdown(ctx.tr(topic.more))
        render_boxes(ctx, topic.boxes)
        if topic.changelog:
            render_changelog(ctx)

        if topic.examples:
            _section(ctx.t("topic.examples"), len(topic.examples))
            holder = ui.column().classes("w-full gap-0")
            with holder:
                ui.spinner(size="lg")
            prepared = await run.io_bound(tables.prepare_topic, ctx.engine, ctx.engine.pristine(), topic)
            holder.clear()
            with holder:
                for i, prep in enumerate(prepared, 1):
                    render_example(ctx, topic, prep, i)
        if topic.after:
            render_markdown(ctx.tr(topic.after))
        if topic.exercises:
            _section(ctx.t("topic.exercises"), len(topic.exercises))
            only_quiz = all(ex.is_quiz for ex in topic.exercises)
            ui.label(ctx.t("topic.quiz_info" if only_quiz else "topic.exercises_info")).classes("section-info")
            for i, ex in enumerate(topic.exercises, 1):
                render_exercise(ctx, ex, str(i), on_solved=lambda: ui.notify("✓", type="positive"))


def changelog_text(lang: str) -> str:
    """The list of versions: CHANGELOG.md (Czech) / CHANGELOG.en.md in the repository root (also on GitHub)."""
    from ..content.loader import ROOT
    path = ROOT / ("CHANGELOG.md" if lang == "cs" else "CHANGELOG.en.md")
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return ""
    # the page has its own heading and intro: from the first version on
    start = text.find("\n## ")
    return text[start + 1:] if start >= 0 else text


def render_changelog(ctx) -> None:
    ui.html(f'<h2 class="section-title" id="changelog">{html.escape(ctx.t("about.changelog"))}</h2>',
            sanitize=False).classes("w-full")
    text = changelog_text(ctx.lang)
    if text:
        render_markdown(text)
    else:
        ui.label(ctx.t("about.changelog_missing")).classes("text-grey-7")


def _section(title: str, count: int) -> None:
    ui.html(f'<h2 class="section-title">{html.escape(title)}<span class="section-count">{count}</span></h2>',
            sanitize=False).classes("w-full")


def render_overview(ctx, overview) -> None:
    rows = "".join(
        f'<div class="ov-label">{html.escape(ctx.t(f"overview.{k}"))}</div>'
        f'<div class="ov-text st-md">{markdown.render(ctx.tr(getattr(overview, k)))}</div>'
        for k in ("what", "why", "when"))
    ui.html(f'<div class="overview"><div class="ov-title">{html.escape(ctx.t("overview.title"))}</div>'
            f'<div class="ov-grid">{rows}</div></div>', sanitize=False).classes("w-full")


def _tr(state: AppState, text) -> str:
    from nicegui import app
    from ..content.model import tr
    lang = app.storage.user.get("lang") or state.config.ui.get("default_language", "cs")
    return tr(text, lang)
