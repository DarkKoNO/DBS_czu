"""Example copies: cleanup policy (Settings, data/site.json) and the periodic cleanup inside the application.

Every user gets a lasting copy of the teaching database for each example / exercise they run
(engine.example_copy). Copies not used for N days are deleted by a timer in the application
(first run shortly after the start, then every [limits] copies_cleanup_interval_h hours);
no cron job, no extra container. The cleanup never runs while a page is being built.
"""
from __future__ import annotations

import asyncio
import datetime
import logging

from .db.engine import CopyStats

KEY_DAYS = "copies_max_age_days"
KEY_LAST = "copies_last_cleanup"
FIRST_DELAY_S = 30                # let the application start first

log = logging.getLogger("sqltrainer")


def example_key(topic_id: str, example_id: str) -> str:
    return f"{topic_id}.{example_id}"


def exercise_key(exercise_id: str) -> str:
    return f"exercise.{exercise_id}"


def default_days(state) -> float:
    """Approved defaults: more users 7 days, one user never (0)."""
    return 7 if state.multi_user else 0


def max_age_days(state) -> float:
    value = state.site.get(KEY_DAYS, None) if state.site is not None else None
    try:
        return max(0.0, float(value)) if value is not None else default_days(state)
    except (TypeError, ValueError):
        return default_days(state)


def last_cleanup(state) -> dict | None:
    value = state.site.get(KEY_LAST, None) if state.site is not None else None
    return value if isinstance(value, dict) else None


def _store(state, stats: CopyStats | None, error: str | None = None) -> None:
    if state.site is None:
        return
    record = {"at": datetime.datetime.now().isoformat(timespec="seconds"),
              "count": stats.count if stats else 0, "bytes": stats.bytes if stats else 0}
    if error:
        record["error"] = error
    try:
        state.site.set(KEY_LAST, record)
    except OSError as e:
        log.warning("cannot store the cleanup info: %s", e)


def cleanup(state) -> CopyStats:
    """Delete copies not used for N days (blocking: call through run.io_bound); raises on failure."""
    stats = state.engine.cleanup_copies(max_age_days(state))
    _store(state, stats)
    if stats.count:
        log.info("cleanup of example copies: %d deleted, %d bytes", stats.count, stats.bytes)
    return stats


async def periodic(state) -> None:
    """The timer: shortly after the start, then every copies_cleanup_interval_h hours."""
    from nicegui import run
    code = "E6006"
    await asyncio.sleep(FIRST_DELAY_S)
    while True:
        try:
            await run.io_bound(cleanup, state)
        except Exception as e:          # never let the timer die; shown in Settings (last cleanup)
            log.warning("%s automatic cleanup of example copies failed: %s", code, e)
            _store(state, None, f"{code} {type(e).__name__}: {e}")
        hours = float(state.config.limits.get("copies_cleanup_interval_h", 6) or 6)
        await asyncio.sleep(max(0.1, hours) * 3600)


def format_size(n: int) -> str:
    size = float(n)
    for unit in ("B", "kB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{n} B"
