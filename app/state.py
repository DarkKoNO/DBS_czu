"""Application-wide services: configuration, database engine, content."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from . import tables
from .accounts import AccountStore
from .auth import AuthProvider, NoAuth, make_auth
from .site_settings import SiteSettings
from .config import Config, load_config
from .content.loader import load_content
from .content.model import Content
from .db.engine import Engine

if TYPE_CHECKING:
    from .db.bundled import BundledServer


def make_bundled(cfg: Config) -> "BundledServer":
    """The manager of the bundled PostgreSQL (programs in runtime/, data in data/postgres/)."""
    from .config import ROOT
    from .db.bundled import BundledServer, default_runtime_dir
    db = cfg.database
    return BundledServer(default_runtime_dir(ROOT), cfg.data_dir / "postgres", port=int(db["bundled_port"]),
                         start_timeout_s=float(db["bundled_start_timeout_s"]), schema=db["pg_schema"])


def build_engine(cfg: Config, bundled: "BundledServer | None" = None) -> Engine:
    """The engine of the configuration. "bundled" starts the server (raises BundledError when it fails)."""
    db = cfg.database
    limits = cfg.limits
    if db["engine"] == "bundled":
        from .db.postgres_engine import PostgresEngine
        server = bundled or make_bundled(cfg)
        info = server.start()
        engine = PostgresEngine(host=info.host, port=info.port, database=info.database, user=info.user,
                                password=info.password, schema=db["pg_schema"],
                                timeout_s=limits["query_timeout_s"], max_rows=limits["max_rows"],
                                label=f"PostgreSQL {info.version} (127.0.0.1:{info.port})")
        if not engine.is_initialized():
            engine.initialize()
        return engine
    if db["engine"] == "postgres":
        from .db.postgres_engine import PostgresEngine
        engine = PostgresEngine(host=db["pg_host"], port=int(db["pg_port"]), database=db["pg_database"],
                                user=db["pg_user"], password=cfg.pg_password, schema=db["pg_schema"],
                                timeout_s=limits["query_timeout_s"], max_rows=limits["max_rows"])
        if not engine.is_initialized():
            engine.initialize()
        return engine
    from .db.sqlite_engine import SQLiteEngine
    # everything stays in data/ (portable); a OneDrive folder is only warned about (in_onedrive)
    return SQLiteEngine(cfg.resolve(db["sqlite_path"]), cfg.data_dir / "sandboxes",
                        timeout_s=limits["query_timeout_s"], max_rows=limits["max_rows"],
                        restricted=cfg.is_web)      # AppState.apply_users sets the final value


def sqlite_fallback(cfg: Config) -> Engine:
    fallback = Config(data={**cfg.data, "database": {**cfg.database, "engine": "sqlite"}},
                      pg_password=cfg.pg_password, path=cfg.path, env_overrides=cfg.env_overrides)
    return build_engine(fallback)


def in_onedrive(path: Path) -> bool:
    """OneDrive locks freshly written files for a moment (WinError 32) and slows SQLite down."""
    return "onedrive" in str(path).lower()


@dataclass
class AppState:
    config: Config
    engine: Engine
    content: Content
    auth: AuthProvider
    engine_error: str | None = None               # external PostgreSQL not reachable (E1002)
    bundled: "BundledServer | None" = None        # bundled PostgreSQL: its state, error (code) and notices
    accounts: AccountStore | None = None          # web mode: user accounts (data/app.db)
    site: SiteSettings | None = None              # settings changed in the app (data/site.json)
    extra: dict = field(default_factory=dict)

    def reload_content(self) -> None:
        self.content = load_content()

    def switch_engine(self, engine: Engine) -> None:
        self.engine = engine
        self.engine_error = None
        self._restrict_engine()
        tables.clear_cache()

    # ------------------------------------------------------------------ one user / more users
    @property
    def multi_user(self) -> bool:
        """More users with login: forced by mode = "web", otherwise switched on by the administrator in
        Settings (data/site.json "multi_user")."""
        return self.config.is_web or bool(self.site is not None and self.site.get("multi_user", False))

    def apply_users(self) -> None:
        """Accounts, login and the stricter SQLite rules for the current setting (start, switch in Settings)."""
        path = self.config.data_dir / "app.db"
        if self.accounts is None and (self.multi_user or path.exists()):
            self.accounts = AccountStore(path)
        single = self.site.get("single_user_account") if self.site is not None else None
        self.auth = make_auth(self.multi_user, self.accounts, single if isinstance(single, int) else None)
        self._restrict_engine()

    def _restrict_engine(self) -> None:
        if hasattr(self.engine, "restricted"):          # SQLite: more users -> stricter authorizer
            self.engine.restricted = self.multi_user

    def stop_bundled(self) -> None:
        """Stop the bundled server (the application closes / another database was chosen)."""
        if self.bundled is not None:
            self.bundled.stop()


def create_state(cfg: Config | None = None) -> AppState:
    cfg = cfg or load_config()
    error = None
    bundled = make_bundled(cfg) if cfg.database["engine"] == "bundled" else None
    try:
        engine = build_engine(cfg, bundled)
    except Exception as e:          # bundled / external PostgreSQL not available -> SQLite, always announced
        from .db.bundled import BundledError
        if cfg.in_docker:           # Docker: PostgreSQL only, no fallback - stop with the reason
            code = getattr(e, "code", "") or type(e).__name__        # E70xx of the bundled server
            detail = getattr(e, "detail", "") or getattr(e, "key", "") or str(e)
            raise SystemExit(f"ERROR [{code}]: PostgreSQL did not start, the application stops: {detail}\n"
                             f"  (details in {cfg.data_dir / 'postgres'}; Docker restarts the container)")
        if isinstance(e, BundledError):
            print(f"WARNING [{e.code}]: the bundled PostgreSQL is not available, using SQLite: {e.detail or e.key}\n"
                  f"  (details in {cfg.data_dir / 'postgres'}; the next start tries again)", file=sys.stderr, flush=True)
        else:
            error = f"{cfg.database['engine']}: {e}"
            print(f"WARNING: {error} - using SQLite", file=sys.stderr, flush=True)
        engine = sqlite_fallback(cfg)
    if bundled is not None and bundled.warning is not None:
        print(f"WARNING [{bundled.warning.code}]: moving to a new PostgreSQL version failed: {bundled.warning.key} {bundled.warning.detail}", file=sys.stderr, flush=True)
    site = SiteSettings(cfg.data_dir / "site.json", {"support_email": cfg.support.get("email", "")})
    state = AppState(cfg, engine, load_content(), NoAuth(), error, bundled, site=site)
    state.apply_users()
    if state.multi_user and state.accounts is not None:
        # nobody can log in without an account: the first administrator (from the environment, else generated)
        created = state.accounts.ensure_admin(os.environ.get("SQLTRAINER_ADMIN_USER", ""),
                                              os.environ.get("SQLTRAINER_ADMIN_PASSWORD", ""),
                                              os.environ.get("SQLTRAINER_ADMIN_EMAIL", ""))
        if created:
            print(f"First administrator account created: {created[0]} / {created[1]}  "
                  "(change the password after the first login)", file=sys.stderr, flush=True)
        if not getattr(engine, "isolated", True):
            print(f"WARNING: more users on PostgreSQL without isolation ({engine.isolation_problem}): "
                  "the users could read each other's data. Give the database user CREATEROLE.",
                  file=sys.stderr, flush=True)
    return state
