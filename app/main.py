"""Database systems PEF CZU (SQL Trainer) – NiceGUI application and routing.

Routes: /  /topic/<id>  /playground  /settings  /search  /practice/exercises  /practice/test
Start with:  python start.py   (or .venv python -m app.main)
"""
from __future__ import annotations

import os
import sys

from fastapi.responses import RedirectResponse
from nicegui import app, ui

from .config import ROOT, load_config
from .state import AppState, create_state
from .ui import theme
from .ui.playground_page import playground_page
from .ui.practice_page import all_exercises_page, mixed_test_page
from .ui.search_page import search_page
from .ui.settings_page import settings_page
from .ui.topic_page import topic_page

STATE: AppState | None = None


def get_state() -> AppState:
    global STATE
    if STATE is None:
        STATE = create_state()
    return STATE


@ui.page("/")
def index():
    content = get_state().content
    first = next((it for g in content.groups for it in g.items if it.topic), None)
    return RedirectResponse(f"/topic/{first.id}" if first else "/playground")


@ui.page("/topic/{topic_id}")
async def topic(topic_id: str):
    await topic_page(get_state(), topic_id)


@ui.page("/playground")
async def playground(lang: str = "sql"):
    await playground_page(get_state(), "ra" if lang == "ra" else "sql")


@ui.page("/practice/exercises")
async def practice_exercises():
    await all_exercises_page(get_state())


@ui.page("/practice/test")
async def practice_test():
    await mixed_test_page(get_state())


@ui.page("/settings")
async def settings():
    await settings_page(get_state())


@ui.page("/search")
async def search(q: str = ""):
    await search_page(get_state(), q)


def main() -> None:
    os.chdir(ROOT)
    cfg = load_config()
    secret = cfg.server.get("storage_secret") or ""
    if cfg.is_web and not secret:
        print("config.toml: [server] storage_secret is required in web mode "
              "(or set SQLTRAINER_SERVER_STORAGE_SECRET).", file=sys.stderr)
        sys.exit(2)
    state = get_state()
    if state.content.errors:
        print("Content problems (the affected pages show the details):", file=sys.stderr)
        for e in state.content.errors:
            print("  -", e, file=sys.stderr)
    theme.install()
    host = cfg.server["host"]
    port = int(cfg.server["port"])
    print(f"SQL Trainer running on http://{'localhost' if host in ('127.0.0.1', '0.0.0.0') else host}:{port}  "
          f"(mode {cfg.mode}, engine {state.engine.name})")
    ui.run(
        title="Database systems PEF CZU",
        host=host,
        port=port,
        show=bool(cfg.server.get("open_browser", True)) and not cfg.is_web,
        storage_secret=secret or "sql-trainer-local",
        reload=os.environ.get("SQLTRAINER_DEV") == "1",
        favicon="🗄️",
        language="cs" if cfg.ui.get("default_language") == "cs" else "en-US",
        show_welcome_message=False,
        reconnect_timeout=10,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
