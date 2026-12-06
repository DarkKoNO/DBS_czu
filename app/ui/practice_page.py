"""Practice pages: all exercises (filter by chapter, solved / not solved) and a mixed test (random selection)."""
from __future__ import annotations

import html
import random

from nicegui import ui

from ..content.model import Exercise, Group, Topic
from ..state import AppState
from .context import PageContext
from .exercise_card import render_exercise
from .layout import fav_star_html, frame

ALL = "_all"
TEST_SIZES = (5, 10, 15, 20)


def _checkable(ctx: PageContext, ex: Exercise) -> bool:
    ex = ex.for_engine(ctx.engine.name)
    return ex.engines is None or ctx.engine.name in ex.engines


def _groups_with_exercises(ctx: PageContext) -> list[tuple[Group, list[Topic]]]:
    out = []
    for g in ctx.content.groups:
        topics = [it.topic for it in g.items if it.topic and it.topic.exercises and not it.topic.errors]
        if topics:
            out.append((g, topics))
    return out


def _frame(state: AppState, item_id: str):
    """Page frame with translated breadcrumbs from menu.yaml."""
    from nicegui import app
    from ..content.model import tr
    lang = app.storage.user.get("lang") or state.config.ui.get("default_language", "cs")
    found = state.content.item(item_id)
    crumbs = [tr(found[0].title, lang), tr(found[1].title, lang)] if found else [item_id]
    return frame(state, active=item_id, crumbs=crumbs, title=crumbs[-1])


def _page_title(ctx: PageContext, key: str, item_id: str) -> None:
    ui.html(f"<h1>{html.escape(ctx.t(key))}{fav_star_html(ctx, item_id)}</h1>", sanitize=False)


def _topic_heading(ctx: PageContext, topic: Topic, solved: int, total: int) -> None:
    ui.html(f'<h2 class="section-title"><a class="practice-topic" href="/topic/{topic.id}">'
            f'{html.escape(ctx.tr(topic.title))}</a>'
            f'<span class="section-count">{solved} / {total}</span></h2>', sanitize=False).classes("w-full")


async def all_exercises_page(state: AppState) -> None:
    with _frame(state, "all-exercises") as ctx:
        _page_title(ctx, "practice.all_title", "all-exercises")
        ui.label(ctx.t("practice.all_info")).classes("text-grey-8")
        groups = _groups_with_exercises(ctx)
        solved_ids = ctx.progress.solved_ids()

        # overview: solved / total per chapter (only exercises that can be checked here)
        with ui.element("div").classes("practice-summary w-full"):
            for g, topics in groups:
                exs = [ex for t in topics for ex in t.exercises if _checkable(ctx, ex)]
                if not exs:
                    continue
                done = sum(ex.id in solved_ids for ex in exs)
                pct = round(100 * done / len(exs)) if exs else 0
                ui.html(f'<div class="ps-row"><span class="ps-name">{html.escape(ctx.tr(g.title))}</span>'
                        f'<span class="ps-bar"><span style="width:{pct}%"></span></span>'
                        f'<span class="ps-num">{done} / {len(exs)}</span></div>', sanitize=False)

        options = {g.id: ctx.tr(g.title) for g, _ in groups}
        options[ALL] = ctx.t("practice.all_chapters")
        start = ctx.storage.get("practice_group")
        if start not in options:
            start = groups[0][0].id if groups else ALL
        with ui.row().classes("items-center gap-4 mt-3"):
            chapter = ui.select(options, value=start, label=ctx.t("practice.chapter")) \
                .props("outlined dense options-dense").classes("min-w-[18rem]")
            only_open = ui.switch(ctx.t("practice.only_unsolved"), value=bool(ctx.storage.get("practice_open")))
        listing = ui.column().classes("w-full gap-0")

        def show() -> None:
            ctx.storage["practice_group"] = chapter.value
            ctx.storage["practice_open"] = only_open.value
            solved = ctx.progress.solved_ids()
            listing.clear()
            shown = 0
            with listing:
                for g, topics in groups:
                    if chapter.value not in (ALL, g.id):
                        continue
                    for t in topics:
                        exs = t.exercises
                        visible = [(i, ex) for i, ex in enumerate(exs, 1)
                                   if not (only_open.value and ex.id in solved)]
                        if not visible:
                            continue
                        _topic_heading(ctx, t, sum(ex.id in solved for ex in exs), len(exs))
                        for i, ex in visible:
                            render_exercise(ctx, ex, str(i), on_solved=lambda: ui.notify("✓", type="positive"))
                            shown += 1
                if not shown:
                    ui.label(ctx.t("practice.nothing")).classes("text-grey-7 mt-4")

        chapter.on_value_change(lambda: show())
        only_open.on_value_change(lambda: show())
        show()


async def mixed_test_page(state: AppState) -> None:
    with _frame(state, "mixed-test") as ctx:
        _page_title(ctx, "practice.test_title", "mixed-test")
        ui.label(ctx.t("practice.test_info")).classes("text-grey-8")
        groups = _groups_with_exercises(ctx)
        pool = {ex.id: (g, t, ex) for g, topics in groups for t in topics for ex in t.exercises
                if _checkable(ctx, ex)}
        saved = ctx.storage.get("mixed_test") or {}
        groups = [(g, ts) for g, ts in groups if any(gg.id == g.id for gg, _, _ in pool.values())]

        with ui.row().classes("items-end gap-4 mt-2"):
            size = ui.select(list(TEST_SIZES), value=saved.get("size", 10), label=ctx.t("practice.test_size")) \
                .props("outlined dense").classes("w-36")
            ids = [g.id for g, _ in groups]
            chosen = ui.select({g.id: ctx.tr(g.title) for g, _ in groups}, multiple=True,
                               value=[i for i in saved.get("groups", []) if i in ids] or ids,
                               label=ctx.t("practice.chapters")) \
                .props("outlined dense use-chips options-dense").classes("min-w-[22rem]")
            ui.button(ctx.t("practice.new_test"), icon="shuffle", on_click=lambda: new_test()).props("color=primary")
        score = ui.html("", sanitize=False).classes("w-full")
        listing = ui.column().classes("w-full gap-0")

        def save(test: dict) -> None:
            ctx.storage["mixed_test"] = test

        def draw_score(test: dict) -> None:
            n, ok = len(test["ids"]), len(test["ok"])
            done = ' <span class="test-done">✓ ' + html.escape(ctx.t("practice.test_done")) + "</span>" \
                if n and ok == n else ""
            score.content = (f'<div class="test-score">{html.escape(ctx.t("practice.test_score", ok=ok, n=n))}'
                             f"{done}</div>")

        def draw(test: dict) -> None:
            listing.clear()
            draw_score(test)
            with listing:
                if not test["ids"]:
                    ui.label(ctx.t("practice.nothing")).classes("text-grey-7 mt-4")
                for i, ex_id in enumerate(test["ids"], 1):
                    _, topic, ex = pool[ex_id]

                    def checked(ok: bool, ex_id=ex_id) -> None:
                        if ok and ex_id not in test["ok"]:
                            test["ok"].append(ex_id)
                            save(test)
                            draw_score(test)

                    render_exercise(ctx, ex, str(i), on_checked=checked,
                                    title=ctx.t("practice.question", n=i, total=len(test["ids"])), prefill=False)
                    with ui.expansion(ctx.t("practice.which_topic")).props("dense").classes("text-sm text-grey-7"):
                        ui.link(ctx.tr(topic.title), f"/topic/{topic.id}")

        def new_test() -> None:
            ids = [i for i, (g, _, _) in pool.items() if g.id in (chosen.value or [])]
            test = {"size": size.value, "groups": list(chosen.value or []),
                    "ids": random.sample(ids, min(int(size.value), len(ids))), "ok": []}
            save(test)
            draw(test)

        if saved.get("ids") and all(i in pool for i in saved["ids"]):
            saved.setdefault("ok", [])
            draw(saved)
        else:
            new_test()
