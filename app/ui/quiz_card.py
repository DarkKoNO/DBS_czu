"""Quiz exercise: a question, options (one or more correct), Check, Try again, Solution, explanations."""
from __future__ import annotations

import html
import json
import random
from typing import Callable

from nicegui import ui

from ..content import markdown
from ..content.model import Exercise
from .context import PageContext
from .example_card import _inline, card_head

ICONS = {True: ("check_box", "check_box_outline_blank"), False: ("radio_button_checked", "radio_button_unchecked")}


def render_quiz(ctx: PageContext, ex: Exercise, number: str, on_solved: Callable[[], None] | None = None,
                on_checked: Callable[[bool], None] | None = None, title: str | None = None) -> None:
    """Same callbacks as render_exercise. Progress stores the chosen options (indices in the YAML order)."""
    order = list(range(len(ex.options)))
    if ex.shuffle:
        random.shuffle(order)
    correct = {i for i, o in enumerate(ex.options) if o.correct}
    chosen: set[int] = set()
    rows: dict[int, ui.element] = {}
    boxes: dict[int, ui.checkbox] = {}
    whys: dict[int, ui.html] = {}
    state = {"locked": False}

    with ui.card().props("flat bordered").classes("st-card st-card-exercise st-card-quiz w-full gap-1"):
        with card_head(title or ctx.t("exercise.title", n=number)):
            ui.html(f'<span class="quiz-kind">{html.escape(ctx.t("quiz.kind"))}</span>', sanitize=False)
            ui.space()
            status = ui.label().classes("text-sm")

        def show_status() -> None:
            if ctx.progress.solved(ex.id):
                status.text = "✓ " + ctx.t("exercise.solved")
                status.classes(replace="text-sm solved-badge")
            else:
                status.text = ctx.t("exercise.unsolved")
                status.classes(replace="text-sm text-grey-6")

        show_status()
        ui.html(f'<div class="quiz-question st-md">{markdown.render(ctx.tr(ex.task))}</div>',
                sanitize=False).classes("w-full")
        ui.label(ctx.t("quiz.choose_all" if ex.multiple else "quiz.choose_one")).classes("quiz-instr")

        checked_icon, unchecked_icon = ICONS[ex.multiple]

        def pick(i: int, value: bool) -> None:
            if state["locked"]:
                boxes[i].set_value(i in chosen)          # answers are fixed until "Try again"
                return
            if value:
                if not ex.multiple:
                    for j in list(chosen):
                        chosen.discard(j)
                        boxes[j].set_value(False)
                chosen.add(i)
            else:
                chosen.discard(i)

        with ui.column().classes("quiz-options w-full gap-1"):
            for i in order:
                opt = ex.options[i]
                with ui.row().classes("quiz-opt w-full no-wrap items-start gap-1") as row:
                    cb = ui.checkbox(value=False, on_change=lambda e, i=i: pick(i, e.value)) \
                        .props(f"dense checked-icon={checked_icon} unchecked-icon={unchecked_icon}")
                    with ui.column().classes("gap-0 min-w-0 grow"):
                        ui.html(f'<span class="quiz-opt-text">{_inline(ctx.tr(opt.text))}</span>', sanitize=False) \
                            .on("click", lambda _, i=i: boxes[i].set_value(not boxes[i].value))
                        why = ui.html("", sanitize=False).classes("quiz-why")
                        why.set_visibility(False)
                rows[i], boxes[i], whys[i] = row, cb, why

        feedback = ui.column().classes("w-full gap-1")
        buttons = ui.row().classes("items-center gap-2 mt-1")

        def mark(i: int, show_mark: bool) -> None:
            opt = ex.options[i]
            rows[i].classes(remove="quiz-good quiz-bad quiz-missed")
            if show_mark:
                if i in chosen:
                    rows[i].classes(add="quiz-good" if opt.correct else "quiz-bad")
                elif opt.correct:
                    rows[i].classes(add="quiz-missed")
            if show_mark and opt.why:
                sign = "✓ " if opt.correct else "✗ "
                whys[i].content = sign + _inline(ctx.tr(opt.why))
                whys[i].set_visibility(True)
            else:
                whys[i].set_visibility(False)

        def explanation() -> None:
            if ex.explanation:
                ui.html(f'<div class="box box-why"><div class="box-title">{ctx.t("quiz.explanation").upper()}</div>'
                        f'<div class="st-md">{markdown.render(ctx.tr(ex.explanation))}</div></div>',
                        sanitize=False).classes("w-full")

        def check() -> None:
            if not chosen:
                ui.notify(ctx.t("quiz.nothing_chosen"), type="warning")
                return
            ok = chosen == correct
            solved_before = ctx.progress.solved(ex.id)
            ctx.progress.record(ex.id, json.dumps(sorted(chosen)), ok)
            state["locked"] = True
            for i in order:                       # only the chosen options are judged
                mark(i, i in chosen)
            feedback.clear()
            with feedback:
                if ok:
                    ui.html(f'<div class="rt-msg" style="font-size:1.05em">✓ {ctx.t("check.correct")}</div>',
                            sanitize=False)
                    explanation()
                elif chosen <= correct:
                    ui.html(f'<div class="quiz-wrong">{html.escape(ctx.t("quiz.incomplete"))}</div>', sanitize=False)
                else:
                    ui.html(f'<div class="quiz-wrong">{html.escape(ctx.t("quiz.wrong"))}</div>', sanitize=False)
            draw_buttons(answered=True, ok=ok)
            show_status()
            if ok and not solved_before and on_solved:
                on_solved()
            if on_checked:
                on_checked(ok)

        def retry() -> None:
            state["locked"] = False
            for i in list(chosen):
                boxes[i].set_value(False)
            chosen.clear()
            for i in order:
                mark(i, False)
            feedback.clear()
            draw_buttons(answered=False, ok=False)

        def solution() -> None:
            state["locked"] = True
            for i in order:
                mark(i, True)
            feedback.clear()
            with feedback:
                ui.label(ctx.t("quiz.solution_info")).classes("text-xs text-grey-7")
                explanation()
            draw_buttons(answered=True, ok=False, solution_shown=True)

        def hint() -> None:
            feedback.clear()
            with feedback:
                ui.html(f'<div class="box box-tip"><div class="box-title">{ctx.t("exercise.hint").upper()}</div>'
                        f'<div class="st-md">{markdown.render(ctx.tr(ex.hint))}</div></div>',
                        sanitize=False).classes("w-full")

        def draw_buttons(answered: bool, ok: bool, solution_shown: bool = False) -> None:
            buttons.clear()
            with buttons:
                if not answered:
                    ui.button(ctx.t("exercise.check"), icon="task_alt", on_click=check).props("color=positive dense")
                    if ex.hint:
                        ui.button(ctx.t("exercise.hint"), icon="lightbulb", on_click=hint).props("dense outline")
                else:
                    ui.button(ctx.t("quiz.retry"), icon="replay", on_click=retry).props("dense outline")
                if not ok and not solution_shown:
                    ui.button(ctx.t("exercise.solution"), icon="visibility", on_click=solution) \
                        .props("dense outline")

        draw_buttons(answered=False, ok=False)
