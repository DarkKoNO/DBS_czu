"""Coloured boxes: remember / warning / oracle / tip / idea / why / engine."""
from __future__ import annotations

import html

from nicegui import ui

from ..content import markdown
from ..content.model import Box
from .context import PageContext


def render_markdown(text: str) -> None:
    ui.html(f'<div class="st-md">{markdown.render(text)}</div>', sanitize=False).classes("w-full")


def render_box(ctx: PageContext, box: Box) -> None:
    if box.type == "engine" and (box.engine or "sqlite") != ctx.engine.name:
        return                       # notes about another engine are not shown
    title = ctx.tr(box.title) if box.title else ""
    default = ctx.t(f"box.{box.type}")
    if box.type == "engine":
        default = ctx.t("box.engine", engine=ctx.t(f"engine.{box.engine or 'sqlite'}"))
    head = html.escape(default.upper())
    if title:
        head += f" – {html.escape(title)}"
    body = markdown.render(ctx.tr(box.text))
    ui.html(f'<div class="box box-{box.type}"><div class="box-title">{head}</div><div class="st-md">{body}</div></div>',
            sanitize=False).classes("w-full")


def render_boxes(ctx: PageContext, boxes: list[Box]) -> None:
    for b in boxes:
        render_box(ctx, b)


def sqlite_diff_kind(engine_name: str, item) -> str | None:
    """"frame" (red, running on SQLite), "note" (PostgreSQL, the item runs only on SQLite) or None."""
    v = getattr(item, "sqlite", None)
    if v is None or not v.diff:
        return None
    if engine_name == "sqlite":
        return "frame"
    return "note" if item.engines == ["sqlite"] else None


def render_sqlite_diff(ctx: PageContext, item) -> None:
    """Red frame on SQLite: what differs from PostgreSQL (field `sqlite.diff` of an example / exercise).

    On PostgreSQL the frame is not shown; an item that runs only on SQLite gets a neutral note instead."""
    kind = sqlite_diff_kind(ctx.engine.name, item)
    if kind is None:
        return
    body = markdown.render(ctx.tr(item.sqlite.diff))
    if kind == "frame":
        ui.html(f'<div class="sqlite-diff" role="note"><div class="sqlite-diff-title">⚠ '
                f'{html.escape(ctx.t("sqlite_diff.title"))}</div><div class="st-md">{body}</div>'
                f'<div class="sqlite-diff-why">{html.escape(ctx.t("sqlite_diff.why"))}</div></div>',
                sanitize=False).classes("w-full")
    else:
        ui.html(f'<div class="engine-only"><b>{html.escape(ctx.t("sqlite_diff.only_sqlite"))}</b>'
                f'<div class="st-md">{body}</div></div>', sanitize=False).classes("w-full")
