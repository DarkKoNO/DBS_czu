"""Database systems PEF CZU (SQL Trainer) – NiceGUI application and routing.

Routes: /  /topic/<id>  /playground  /settings  /search  /practice/exercises  /practice/test
        more users: /login  /logout  /account  /students (teachers)  /users (admins)
Start with:  python start.py   (or .venv python -m app.main)
"""
from __future__ import annotations

import atexit
import contextlib
import os
import sys

from fastapi import Request
from fastapi.responses import PlainTextResponse, RedirectResponse
from nicegui import app, background_tasks, ui

from .config import ROOT, load_config
from . import browser_exit, copies
from .state import AppState, create_state, in_onedrive
from .ui import theme
from .ui.erd_editor import erd_editor_page
from .ui.account_pages import account_page, login_page, login_redirect, logout, safe_next, users_page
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


def guard(request: Request, role: str | None = None) -> RedirectResponse | None:
    """Web mode: a page only for a logged-in user (a new password first, if it must be changed).
    role "teacher" / "admin": only for these roles (others go to the home page)."""
    state = get_state()
    if not state.auth.requires_login:
        return None
    user = state.auth.current_user(app.storage.user)
    path = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    if user is None:
        return RedirectResponse(login_redirect(path))
    if user.must_change and request.url.path != "/account":
        return RedirectResponse("/account")
    if role == "teacher" and not user.is_teacher or role == "admin" and not user.is_admin:
        return RedirectResponse("/")
    return None


@ui.page("/")
def index(request: Request):
    if redirect := guard(request):
        return redirect
    content = get_state().content
    first = next((it for g in content.groups for it in g.items if it.topic), None)
    return RedirectResponse(f"/topic/{first.id}" if first else "/playground")


@ui.page("/topic/{topic_id}")
async def topic(request: Request, topic_id: str):
    if redirect := guard(request):
        return redirect
    await topic_page(get_state(), topic_id)


@ui.page("/playground")
async def playground(request: Request, lang: str = "sql"):
    if redirect := guard(request):
        return redirect
    await playground_page(get_state(), "ra" if lang == "ra" else "sql")


@ui.page("/practice/exercises")
async def practice_exercises(request: Request):
    if redirect := guard(request):
        return redirect
    await all_exercises_page(get_state())


@ui.page("/practice/test")
async def practice_test(request: Request):
    if redirect := guard(request):
        return redirect
    await mixed_test_page(get_state())


@ui.page("/settings")
async def settings(request: Request):
    if redirect := guard(request):
        return redirect
    await settings_page(get_state())


@ui.page("/erd-editor")
async def erd_editor(request: Request, ds: str = ""):
    if redirect := guard(request, "admin"):
        return redirect
    await erd_editor_page(get_state(), ds)


@ui.page("/search")
async def search(request: Request, q: str = ""):
    if redirect := guard(request):
        return redirect
    await search_page(get_state(), q)


@app.get("/healthz")
def healthz():
    """Docker healthcheck: the server answers and the teaching database can be read."""
    state = get_state()
    state.engine.run("SELECT 1", state.engine.pristine())
    return PlainTextResponse("ok")


# ------------------------------------------------------------------ web mode: accounts
@ui.page("/login")
def login(request: Request, next: str = "/"):     # noqa: A002 (query parameter name)
    state = get_state()
    if not state.auth.requires_login:
        return RedirectResponse("/")
    if state.auth.current_user(app.storage.user) is not None:
        return RedirectResponse(safe_next(next))
    login_page(state, next, request.client.host if request.client else "")


@ui.page("/logout")
def logout_route():
    logout(app.storage.user)
    return RedirectResponse("/login" if get_state().auth.requires_login else "/")


@ui.page("/account")
async def account(request: Request):
    if not get_state().auth.requires_login:
        return RedirectResponse("/settings")
    if redirect := guard(request):
        return redirect
    await account_page(get_state())


@ui.page("/users")
async def users(request: Request):
    if not get_state().auth.requires_login:
        return RedirectResponse("/settings")
    if redirect := guard(request, "admin"):
        return redirect
    await users_page(get_state())


@ui.page("/students")
async def students(request: Request):
    if not get_state().auth.requires_login:
        return RedirectResponse("/settings")
    if redirect := guard(request, "teacher"):
        return redirect
    await users_page(get_state(), mine=True)


def _on_exception(e: Exception) -> None:
    """E9001: an error nobody expected (a bug): written to the log and shown to the user with the code."""
    import logging
    from . import i18n
    from .errors import error_message
    logging.getLogger("sqltrainer").error("E9001 unexpected error", exc_info=e)
    try:
        state = get_state()
        lang = app.storage.user.get("lang") or state.config.ui.get("default_language", "cs")
        t = lambda key, **p: i18n.t(key, lang, **p)          # noqa: E731
        email = str(state.site.get("support_email", "") or "") if state.site else ""
        ui.notify(error_message(t, "E9001", t("error.unexpected", error=f"{type(e).__name__}: {e}"), email),
                  type="negative", multi_line=True, close_button=t("common.close"), timeout=0)
    except Exception:          # no page to show it on (e.g. a background task)
        pass


def storage_secret(cfg) -> str:
    """The secret that signs the login cookies: configured, else generated once into data/storage_secret.
    A known or short value would let anyone forge a session."""
    secret = cfg.server.get("storage_secret") or ""
    if secret:
        if len(secret) < 16 or secret.startswith("change-me"):
            print("SQLTRAINER_SERVER_STORAGE_SECRET ([server] storage_secret in config.toml) must be a long "
                  "random string of at least 16 characters, not the placeholder from the compose file - or leave "
                  "it empty and the application generates one into data/storage_secret.", file=sys.stderr)
            sys.exit(2)
        return secret
    path = cfg.data_dir / "storage_secret"
    try:
        secret = path.read_text(encoding="utf-8").strip()
    except OSError:
        secret = ""
    if len(secret) < 16:
        import secrets
        secret = secrets.token_urlsafe(32)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(secret, encoding="utf-8")
        with contextlib.suppress(OSError):
            path.chmod(0o600)
    return secret


def listen_host(cfg, state: AppState) -> str:
    """Other computers may connect only when they must log in: without more users everybody who reaches
    the application would be its administrator. (Docker: the port mapping decides, see docker-compose.yml.)"""
    host = cfg.server["host"]
    if host not in ("127.0.0.1", "localhost", "::1") and not state.multi_user and not cfg.in_docker:
        print(f"WARNING: listening on {host} needs more users (Settings); listening on 127.0.0.1 only.",
              file=sys.stderr, flush=True)
        return "127.0.0.1"
    return host


def main() -> None:
    os.chdir(ROOT)
    cfg = load_config()
    secret = storage_secret(cfg)
    state = get_state()
    if state.content.errors:
        print("Content problems (the affected pages show the details):", file=sys.stderr)
        for e in state.content.errors:
            print("  -", e, file=sys.stderr)
    if in_onedrive(ROOT):
        # not moved automatically (approved): a warning in the console and once in the application
        print("WARNING: the application runs in a OneDrive folder; for reliable operation move it elsewhere "
              "(OneDrive locks freshly written database files).", file=sys.stderr)
        state.extra["onedrive"] = os.urandom(4).hex()      # id of this start: the notice once per start
    # the bundled PostgreSQL stops with the application; after a crash the next start finds it running
    state.extra["start_id"] = os.urandom(4).hex()          # notices about the database: once per start
    app.on_shutdown(state.stop_bundled)
    atexit.register(state.stop_bundled)
    # deleting example copies not used for N days (Settings): a timer in the application, no cron
    app.on_startup(lambda: background_tasks.create(copies.periodic(get_state()), name="copies-cleanup"))
    # local, one user: closing the browser window ends the application (and the console window of start.bat)
    local = not cfg.is_web and not cfg.in_docker
    exit_on_close = local and bool(cfg.server.get("exit_on_browser_close", True))
    if exit_on_close:
        app.on_startup(lambda: background_tasks.create(
            browser_exit.watch(lambda: not get_state().multi_user), name="browser-exit"))
    theme.install(author=not state.multi_user and not cfg.in_docker)
    app.on_exception(_on_exception)
    app.add_static_files("/static", ROOT / "app" / "static")      # erd.js, vendor/viz-standalone.js
    host = listen_host(cfg, state)
    port = int(cfg.server["port"])
    users = "more users" if state.multi_user else "one user"
    print(f"SQL Trainer running on http://{'localhost' if host in ('127.0.0.1', '0.0.0.0') else host}:{port}  "
          f"({users}, engine {state.engine.name})")
    if local:                   # the console window of start.bat: keep it open; how the application ends
        print(browser_exit.console_notice(exit_on_close and not state.multi_user), flush=True)
    ui.run(
        title="Database systems PEF CZU",
        host=host,
        port=port,
        show=bool(cfg.server.get("open_browser", True)) and not cfg.is_web and not cfg.in_docker,
        storage_secret=secret,
        reload=os.environ.get("SQLTRAINER_DEV") == "1",
        favicon="🗄️",
        language="cs" if cfg.ui.get("default_language") == "cs" else "en-US",
        show_welcome_message=False,
        reconnect_timeout=10,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
