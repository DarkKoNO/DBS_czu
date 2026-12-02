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
