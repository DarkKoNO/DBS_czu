"""One look for every action button on the pages (cards, editors, playground): same height, font, icon size,
no capitals. kind: primary (Run), positive (Check), outline (everything else), negative (destructive),
flat (a small link-like action). The look itself is the CSS class st-btn in theme.py."""
from __future__ import annotations

from typing import Any, Callable

from nicegui import ui

KINDS = {
    "primary": "unelevated color=primary",
    "positive": "unelevated color=positive",
    "outline": "outline color=primary",
    "negative": "outline color=negative",
    "flat": "flat color=primary",
}


def st_button(label: str, icon: str | None = None, on_click: Callable[..., Any] | None = None, *,
              kind: str = "outline", disable: bool = False) -> ui.button:
    btn = ui.button(label, icon=icon, on_click=on_click)
    btn.props(f"dense no-caps {KINDS[kind]}" + (" disable" if disable else "")).classes(f"st-btn st-btn-{kind}")
    return btn
