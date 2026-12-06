"""One look for every action button on the pages (cards, editors, playground): same height, font, icon size,
no capitals. kind: primary (Run, Check), tool (ERD, Tables: light blue), outline (everything else),
negative (destructive), flat (a small link-like action). The look itself is the CSS class st-btn in theme.py.

The order of the buttons under an example and under an exercise is defined here only (EXAMPLE_ORDER,
EXERCISE_ORDER): the cards create their buttons in any order and arrange() puts them in place."""
from __future__ import annotations

from typing import Any, Callable, Iterable

from nicegui import ui

KINDS = {
    "primary": "unelevated color=primary",
    "tool": "unelevated",
    "outline": "outline color=primary",
    "negative": "outline color=negative",
    "flat": "flat color=primary",
}

# keys of the buttons, left to right; a card leaves out the buttons it does not have
EXAMPLE_ORDER = ("erd", "tables", "rerun", "edit")
EXERCISE_ORDER = ("run", "check", "erd", "tables", "translate", "hint", "solution")


def st_button(label: str, icon: str | None = None, on_click: Callable[..., Any] | None = None, *,
              kind: str = "outline", disable: bool = False) -> ui.button:
    # tool buttons take their colours from theme.py only (NiceGUI's default color adds !important bg-primary)
    btn = ui.button(label, icon=icon, on_click=on_click, color=None if kind == "tool" else "primary")
    btn.props(f"dense no-caps {KINDS[kind]}" + (" disable" if disable else "")).classes(f"st-btn st-btn-{kind}")
    return btn


def arrange(row: ui.element, buttons: dict[str, ui.element | None], order: Iterable[str]) -> None:
    """Move the buttons into row in the given order (missing keys / None are skipped)."""
    present = [buttons[k] for k in order if buttons.get(k) is not None]
    for i, btn in enumerate(present):
        btn.move(row, target_index=i)
