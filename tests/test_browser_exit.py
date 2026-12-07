"""Local mode: the application ends once no browser tab was connected for a while (app/browser_exit.py)."""
from __future__ import annotations

import asyncio

from app import browser_exit


def _run(states: list[bool], active: bool = True, grace: int = 3) -> int | None:
    """states: connected() per tick; returns the tick at which stop() was called (None: never).
    The run ends when the ticks are used up (active() counts them, so an inactive watch ends too)."""
    tick = {"n": 0}

    def is_active() -> bool:
        tick["n"] += 1
        if tick["n"] > len(states):
            raise asyncio.CancelledError
        return active

    stopped: list[int] = []

    async def main() -> None:
        try:
            await browser_exit.watch(is_active, lambda: states[tick["n"] - 1],
                                     lambda: stopped.append(tick["n"]), tick_s=0, grace_ticks=grace)
        except asyncio.CancelledError:
            pass
    asyncio.run(asyncio.wait_for(main(), timeout=10))
    return stopped[0] if stopped else None


def test_stops_after_the_browser_is_gone():
    assert _run([True, True, False, False, False, False]) == 5


def test_reload_within_grace_keeps_running():
    assert _run([True, False, False, True, False, False, True, True]) is None


def test_waits_for_the_first_browser():
    """The start may take a while to open the browser: no stop before it connected once."""
    assert _run([False] * 10) is None


def test_more_users_never_stop():
    assert _run([True] + [False] * 10, active=False) is None


def test_console_notice_in_both_languages():
    text = browser_exit.console_notice(True)
    assert "Keep this window open" in text and "Toto okno nechte otevřené" in text
    assert f"{browser_exit.GRACE_TICKS} seconds" in text and f"{browser_exit.GRACE_TICKS} sekund" in text
    assert "seconds" not in browser_exit.console_notice(False)
