"""Exercise: task, empty editor, Run, Check, Hint, Solution, solved / not solved."""
from __future__ import annotations

from typing import Callable

from nicegui import run, ui

from .. import checker
from ..copies import exercise_key
from ..content import markdown
from ..content.model import Exercise
from ..db.engine import strip_marks
from ..tables import TableData
from .buttons import EXERCISE_ORDER, arrange, set_open, st_button
from .boxes import render_markdown, render_sqlite_diff
from .context import PageContext
from .card_tools import CardTools
from .erd import erd_tables_attr
from .example_card import card_head, not_runnable_text, task_bar
from .quiz_card import render_quiz
from .result_table import error_html, table_html
from .ra_editor import RaEditor
from .sql_editor import SqlEditor


def render_exercise(ctx: PageContext, ex: Exercise, number: str, on_solved: Callable[[], None] | None = None,
                    on_checked: Callable[[bool], None] | None = None, title: str | None = None,
                    prefill: bool = True) -> None:
    """on_solved: first time solved ever; on_checked(ok): after every check (e.g. the score of a test)."""
    if ex.is_quiz:
        render_quiz(ctx, ex, number, on_solved=on_solved, on_checked=on_checked, title=title)
        return
    ex = ex.for_engine(ctx.engine.name)          # SQLite may have its own reference solution
    runnable = ex.engines is None or ctx.engine.name in ex.engines
    # the data model highlights the tables of the exercise while its editor is active
    card_props = f'flat bordered data-erd-tables="{erd_tables_attr(ex.solution)}"'
    with ui.card().props(card_props).classes("st-card st-card-exercise w-full gap-1") as card:
        with card_head(title or ctx.t("exercise.title", n=number)):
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
        task_bar(ctx, ctx.tr(ex.task))
        render_sqlite_diff(ctx, ex)
        if not runnable and ex.engines != ["sqlite"]:
            ui.label(not_runnable_text(ctx, ex.engines, "exercise")).classes("text-sm text-purple-8")
        start = ctx.progress.last_sql(ex.id) if prefill else ""
        # Run works in the user's own copy of the exercise, Check always on the original data
        editor = RaEditor(ctx, start, height=110) if ex.language == "ra" else             SqlEditor(ctx, start, height=110, copy_key=exercise_key(ex.id), note_key="copies.exercise_note")
        feedback = ui.column().classes("w-full gap-1")
        extra = ui.column().classes("w-full gap-1")

        async def do_check() -> None:
            sql = editor.value
            feedback.clear()
            result = await run.io_bound(checker.check, ctx.engine, ctx.sandbox, ex, sql)
            solved_before = ctx.progress.solved(ex.id)
            ctx.progress.record(ex.id, sql, result.ok)
            with feedback:
                if result.ok:
                    ui.html(f'<div class="rt-msg" style="font-size:1.05em">✓ {ctx.t("check.correct")}</div>',
                            sanitize=False)
                    if ex.note:
                        render_markdown(ctx.tr(ex.note))
                elif result.ra_error is not None:
                    err, src = result.ra_error
                    ui.html(error_html(f"{ctx.t(result.code)}\n{err.message(src, ctx.t)}"), sanitize=False)
                elif result.error:
                    ui.html(error_html(f"{ctx.t(result.code)}\n{result.error}"), sanitize=False)
                else:
                    ui.html(error_html(ctx.t(result.code, **result.params)), sanitize=False)
                    if result.extra_rows or result.missing_rows:
                        with ui.expansion(ctx.t("check.show_diff")).classes("w-full").props("dense"):
                            ncols = len(result.columns)
                            if result.extra_rows:
                                ui.label(ctx.t("check.extra_rows")).classes("text-sm font-medium")
                                ui.html(table_html(TableData(result.columns, result.extra_rows),
                                                   empty_text=""), sanitize=False)
                            if result.missing_rows:
                                ui.label(ctx.t("check.missing_rows_list")).classes("text-sm font-medium")
                                cols = result.columns or [f"#{i + 1}" for i in range(ncols)]
                                ui.html(table_html(TableData(cols, result.missing_rows), empty_text=""),
                                        sanitize=False)
            show_status()
            if result.ok and not solved_before and on_solved:
                on_solved()
            if on_checked:
                on_checked(result.ok)

        async def remember_sql(results, error) -> None:
            ctx.progress.record(ex.id, editor.value, False)

        editor.after_run = remember_sql

        shown = {"panel": None}

        def toggle(panel: str) -> None:
            extra.clear()
            shown["panel"] = None if shown["panel"] == panel else panel
            for key in ("hint", "solution"):          # only one of the two panels is open at a time
                if key in btns:
                    set_open(btns[key], shown["panel"] == key, ctx.t(f"exercise.{key}_close"))
            if shown["panel"] is None:
                return
            with extra:
                if panel == "hint":
                    text = ctx.tr(ex.hint)
                    ui.html(f'<div class="box box-tip"><div class="box-title">{ctx.t("exercise.hint").upper()}</div>'
                            f'<div class="st-md">{markdown.render(text)}</div></div>', sanitize=False).classes("w-full")
                    return
                ui.label(ctx.t("exercise.solution_info")).classes("text-xs text-grey-7")
                ui.html(markdown.code_block(ex.solution, ex.language), sanitize=False).classes("w-full")
                st_button(ctx.t("exercise.copy_solution"), "content_copy",
                          lambda: editor.set_value(ex.solution.strip() if ex.language == "ra"
                                                            else strip_marks(ex.solution).strip()))
                if ex.note:
                    render_markdown(ctx.tr(ex.note))

        tools = CardTools(ctx, card, ex.solution, copy_key=exercise_key(ex.id) if ex.language != "ra" else None)
        btns: dict = {"run": editor.run_btn, "reset": getattr(editor, "reset_btn", None),
                      "translate": editor.translate_btn}
        with editor.buttons:
            btns["check"] = st_button(ctx.t("exercise.check"), "check_circle", do_check, kind="primary",
                                      disable=not runnable)
            if ex.hint:
                btns["hint"] = st_button(ctx.t("exercise.hint"), "lightbulb", lambda: toggle("hint"))
            btns["solution"] = st_button(ctx.t("exercise.solution"), "visibility", lambda: toggle("solution"))
            btns.update(tools.buttons())
        arrange(editor.buttons, btns, EXERCISE_ORDER)
