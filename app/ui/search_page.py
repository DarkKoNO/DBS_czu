"""Full-text search in the content (titles, theory, examples, exercises)."""
from __future__ import annotations

import html
import re

from nicegui import ui

from ..content.markdown import plain_text
from ..content.model import tr
from ..state import AppState
from .layout import frame


def search(state: AppState, query: str, lang: str) -> list[tuple[str, str, str]]:
    """[(topic id, title, snippet)] ordered by relevance."""
    words = [w for w in re.split(r"\s+", query.lower().strip()) if w]
    if not words:
        return []
    hits = []
    for group in state.content.groups:
        for it in group.items:
            topic = it.topic
            title = tr(it.title, lang)
            parts = [title]
            if topic:
                parts += [tr(topic.title, lang), plain_text(tr(topic.theory, lang)), plain_text(tr(topic.more, lang))]
                parts += [plain_text(tr(b.text, lang)) for b in topic.boxes]
                for ex in topic.examples:
                    parts += [plain_text(tr(ex.task, lang)), ex.sql, plain_text(tr(ex.after, lang))]
                for ex in topic.exercises:
                    parts += [plain_text(tr(ex.task, lang)), ex.solution]
                    parts += [plain_text(tr(o.text, lang)) for o in ex.options]
            text = " ".join(p for p in parts if p)
            low = text.lower()
            if all(w in low for w in words):
                score = sum(low.count(w) for w in words) + (10 if all(w in title.lower() for w in words) else 0)
                pos = low.find(words[0])
                snippet = " ".join(text[max(0, pos - 70):pos + 130].split())
                hits.append((score, it.id, title, snippet))
    hits.sort(key=lambda h: -h[0])
    return [(i, t, s) for _, i, t, s in hits]


async def search_page(state: AppState, q: str = "") -> None:
    with frame(state, title_key="search.title") as ctx:
        ui.html(f"<h1>{html.escape(ctx.t('search.title'))}</h1>", sanitize=False)
        box = ui.input(ctx.t("search.placeholder"), value=q).props("outlined dense clearable autofocus").classes("w-96")
        results = ui.column().classes("w-full gap-2 mt-2")

        def show() -> None:
            results.clear()
            hits = search(state, box.value or "", ctx.lang)
            with results:
                if (box.value or "").strip() and not hits:
                    ui.label(ctx.t("search.none")).classes("text-grey-7")
                for topic_id, title, snippet in hits:
                    with ui.column().classes("gap-0"):
                        ui.link(title, f"/topic/{topic_id}").classes("text-base font-medium")
                        ui.label("… " + snippet + " …").classes("text-sm text-grey-7")

        box.on("keydown.enter", show)
        box.on_value_change(lambda: show())
        show()
