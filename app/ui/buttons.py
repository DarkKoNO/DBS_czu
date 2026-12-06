"""One look for every action button on the pages (cards, editors, playground): same height, font, icon size,
no capitals. kind: primary (Run, Check: actions), outline (everything else), negative (destructive),
flat (a small link-like action). The look itself is the CSS class st-btn in theme.py.

Icons are Material Symbols Outlined (bundled with NiceGUI, so they work offline): st_button adds the prefix.

A button that opens a panel (Edit query, Tables, Hint, Solution) is a toggle: set_open() switches its label
to "Close …", its icon to a cross and its colour to the open state (class st-btn-on).

The order of the buttons under an example and under an exercise is defined here only (EXAMPLE_ORDER,
EXERCISE_ORDER): the cards create their buttons in any order and arrange() puts them in place."""
from __future__ import annotations

from typing import Any, Callable, Iterable

from nicegui import ui

KINDS = {
    "primary": "unelevated color=primary",
    "outline": "outline color=primary",
    "negative": "outline color=negative",
    "flat": "flat color=primary",
}

# keys of the buttons, left to right; a card leaves out the buttons it does not have
EXAMPLE_ORDER = ("erd", "tables", "edit")
EXERCISE_ORDER = ("run", "reset", "check", "erd", "tables", "translate", "hint", "solution")

CLOSE_ICON = "close"


def icon_name(icon: str | None) -> str | None:
    """Material Symbols Outlined unless the name already has a prefix (e.g. sym_r_, o_)."""
    if not icon or icon.startswith(("sym_", "o_", "r_", "s_", "img:")):
        return icon
    return f"sym_o_{icon}"


def st_button(label: str, icon: str | None = None, on_click: Callable[..., Any] | None = None, *,
              kind: str = "outline", disable: bool = False) -> ui.button:
    btn = ui.button(label, icon=icon_name(icon), on_click=on_click)
    btn.props(f"dense no-caps {KINDS[kind]}" + (" disable" if disable else "")).classes(f"st-btn st-btn-{kind}")
    btn._st_closed = (label, icon_name(icon))          # what set_open(False) restores
    return btn


def set_open(btn: ui.button, is_open: bool, open_label: str) -> None:
    """Show a toggle button as open ("Close …", cross, light blue) or closed (its own label and icon)."""
    label, icon = btn._st_closed
    btn.text = open_label if is_open else label
    btn._props["icon"] = icon_name(CLOSE_ICON) if is_open else icon
    btn.update()
    btn.classes(add="st-btn-on") if is_open else btn.classes(remove="st-btn-on")


def arrange(row: ui.element, buttons: dict[str, ui.element | None], order: Iterable[str]) -> None:
    """Move the buttons into row in the given order (missing keys / None are skipped)."""
    present = [buttons[k] for k in order if buttons.get(k) is not None]
    for i, btn in enumerate(present):
        btn.move(row, target_index=i)
