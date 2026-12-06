"""Per-page context: language, user, sandbox, progress, open table windows."""
from __future__ import annotations

from typing import Callable

from nicegui import app

from .. import i18n
from ..auth import LOCAL_USER, User
from ..content.model import tr
from ..db.engine import Sandbox
from ..progress import AccountProgress, FileProgress, Progress
from ..state import AppState


class PageContext:
    def __init__(self, state: AppState):
        self.state = state
        self.storage = app.storage.user
        cfg = state.config
        lang = self.storage.get("lang") or cfg.ui.get("default_language", "cs")
        self.lang = lang if lang in i18n.languages() else i18n.FALLBACK
        self.font_scale = float(self.storage.get("font_scale", cfg.ui.get("font_scale", 1.0)))
        self.dark = bool(self.storage.get("dark", False))
        # web pages are only built for a logged-in user (main.py redirects to /login otherwise)
        self.user: User = state.auth.current_user(self.storage) or LOCAL_USER
        if self.user.account_id is not None and state.accounts is not None:
            self.progress = Progress(AccountProgress(state.accounts, self.user.account_id))
        else:
            self.progress = Progress(FileProgress(cfg.data_dir / "progress.json"))
        self._my_db: Sandbox | None = None
        # the example copy the user ran SQL in last on this page: table windows show it (ctx.view_db)
        self.active_copy: Sandbox | None = None
        # which database the page works with: "teaching" = the shared read-only database (every run is
        # rolled back), "mine" = the user's own database. Content pages use "teaching", the playground
        # lets the user choose.
        self.db_choice = "teaching"
        self.windows = None                       # TableWindows, set by the layout
        self.header_slot = None                   # ui.row in the top bar for page-specific buttons
        self.erd_dataset: str | None = "cinema"   # dataset shown by the data model window (None = all tables)
        self._change_listeners: list[Callable[[], None]] = []

    # ------------------------------------------------------------------ helpers
    @property
    def engine(self):
        return self.state.engine

    @property
    def content(self):
        return self.state.content

    @property
    def sandbox(self) -> Sandbox:
        """The database the page runs SQL in (see db_choice)."""
        return self.my_db if self.db_choice == "mine" else self.engine.pristine()

    @property
    def read_only(self) -> bool:
        return self.sandbox.pristine

    @property
    def my_db(self) -> Sandbox:
        """The user's own database (created with all datasets on first use)."""
        if self._my_db is None or self._my_db.location == "":
            self._my_db = self.engine.create_sandbox(self.user.id)
        return self._my_db

    @property
    def view_db(self) -> Sandbox:
        """The database shown by table windows / the data model: the last used example copy, if any."""
        if self.db_choice == "teaching" and self.active_copy is not None:
            return self.active_copy
        return self.sandbox

    def example_copy(self, key: str, *, create: bool = True) -> Sandbox | None:
        """The user's lasting copy of one example / exercise (blocking: call through run.io_bound)."""
        return self.engine.example_copy(self.user.id, key, create=create)

    def reset_sandbox_handle(self) -> None:
        self._my_db = None

    # ------------------------------------------------------------------ favorite pages (stars in the menu)
    @property
    def _fav_key(self) -> str:
        return "favorites" if self.user.account_id is None else f"favorites:{self.user.id}"

    @property
    def favorites(self) -> list[str]:
        value = self.storage.get(self._fav_key) or []
        return [str(x) for x in value] if isinstance(value, list) else []

    def set_favorite(self, item_id: str, on: bool) -> None:
        if not item_id or self.content.item(item_id) is None:
            return
        favs = [f for f in self.favorites if f != item_id]
        if on:
            favs.append(item_id)
        self.storage[self._fav_key] = favs

    def t(self, key: str, **params) -> str:
        return i18n.t(key, self.lang, **params)

    def tr(self, text) -> str:
        return tr(text, self.lang)

    @property
    def support_email(self) -> str:
        """The administrator's e-mail shown in error messages (Settings, data/site.json)."""
        site = self.state.site
        return str(site.get("support_email", "") or "") if site is not None else ""

    @property
    def multi_user(self) -> bool:
        """More users with login (Settings; forced by mode = "web")."""
        return self.state.multi_user

    @property
    def layouts_in_data(self) -> bool:
        """The default data model layout is saved to data/ (server, Docker), not into the repository."""
        return self.multi_user or self.state.config.in_docker

    @property
    def can_admin(self) -> bool:
        """Database settings, user management (one user: always)."""
        return (not self.multi_user) or self.user.is_admin

    @property
    def can_see_users(self) -> bool:
        """The list of (own) students and their progress (teachers and admins, more users only)."""
        return self.multi_user and self.user.is_teacher

    # ------------------------------------------------------------------ change notifications
    def on_change(self, callback: Callable[[], None]) -> None:
        self._change_listeners.append(callback)

    def data_changed(self) -> None:
        """Called after a successful DML/DDL in the sandbox: refresh windows and listeners."""
        if self.windows is not None:
            self.windows.refresh_all()
        for cb in list(self._change_listeners):
            try:
                cb()
            except Exception:       # a closed element must not break the others
                pass
