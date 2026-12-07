"""Local mode: the application ends when its browser window is closed ([server] exit_on_browser_close).

Then start.py returns and the console window of start.bat closes too; the bundled PostgreSQL stops in the
normal shutdown (state.stop_bundled), the watchdog (app/db/pg_watchdog.py) is only the safety net.

A tick every second checks whether any browser tab is connected (NiceGUI Client.has_socket_connection).
The application ends after GRACE_TICKS ticks in a row without one, and only after a browser was connected
at least once (the start may take a while to open it). Counting ticks, not clock time: after the computer
sleeps, the browser gets its ticks to reconnect. The grace also covers a reload and moving between pages
(the next page renders before its socket connects).

Not with more users, in web mode or in Docker: there the application serves others and must keep running.
"""
from __future__ import annotations

import asyncio
import sys
from typing import Callable

from nicegui import Client, app

GRACE_TICKS = 15
TICK_S = 1.0


def console_notice(exit_on_close: bool) -> str:
    """What the console window of start.bat says at the start (local mode), in English and Czech."""
    line = "-" * 78
    if exit_on_close:
        en = (" Keep this window open: the web application runs in it.\n"
              f" When you close the browser window, the application stops after about {GRACE_TICKS} seconds\n"
              " and this window closes by itself. You can also close this window yourself.")
        cs = (" Toto okno nechte otevřené: běží v něm webová aplikace.\n"
              f" Po zavření okna prohlížeče se aplikace asi za {GRACE_TICKS} sekund ukončí\n"
              " a toto okno se samo zavře. Můžete ho zavřít i ručně.")
    else:
        en = (" Keep this window open: the web application runs in it.\n"
              " To stop the application, close this window.")
        cs = (" Toto okno nechte otevřené: běží v něm webová aplikace.\n"
              " Aplikaci ukončíte zavřením tohoto okna.")
    return f"{line}\n{en}\n\n{cs}\n{line}"


def any_browser() -> bool:
    return any(c.has_socket_connection for c in list(Client.instances.values()))


async def watch(active: Callable[[], bool], connected: Callable[[], bool] = any_browser,
                stop: Callable[[], None] = app.shutdown, tick_s: float = TICK_S,
                grace_ticks: int = GRACE_TICKS) -> None:
    """Call stop() once no browser was connected for grace_ticks ticks in a row (while active())."""
    seen = False
    missing = 0
    while True:
        await asyncio.sleep(tick_s)
        if not active():
            missing = 0
            continue
        if connected():
            seen, missing = True, 0
            continue
        if not seen:
            continue
        missing += 1
        if missing >= grace_ticks:
            print("The browser window was closed - stopping SQL Trainer.\n"
                  "Okno prohlížeče je zavřené - ukončuji SQL Trainer.", flush=True)
            sys.stdout.flush()
            stop()
            return
