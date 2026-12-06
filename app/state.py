"""Application-wide services: configuration, database engine, content."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from . import tables
from .accounts import AccountStore
from .auth import AuthProvider, make_auth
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
                        restricted=cfg.is_web)


def sqlite_fallback(cfg: Config) -> Engine:
    fallback = Config(data={**cfg.data, "database": {**cfg.database, "engine": "sqlite"}},
                      pg_password=cfg.pg_password, path=cfg.path)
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
        tables.clear_cache()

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
        if isinstance(e, BundledError):
            print(f"WARNING [{e.code}]: the bundled PostgreSQL is not available, using SQLite: {e.detail or e.key}\n"
                  f"  (details in {cfg.data_dir / 'postgres'}; the next start tries again)", file=sys.stderr, flush=True)
        else:
            error = f"{cfg.database['engine']}: {e}"
            print(f"WARNING: {error} - using SQLite", file=sys.stderr, flush=True)
        engine = sqlite_fallback(cfg)
    if bundled is not None and bundled.warning is not None:
        print(f"WARNING [{bundled.warning.code}]: moving to a new PostgreSQL version failed: {bundled.warning.key} {bundled.warning.detail}", file=sys.stderr, flush=True)
    accounts = None
    if cfg.is_web:
        accounts = AccountStore(cfg.data_dir / "app.db")
        created = accounts.ensure_admin(os.environ.get("SQLTRAINER_ADMIN_USER", ""),
                                        os.environ.get("SQLTRAINER_ADMIN_PASSWORD", ""))
        if created:
            print(f"First administrator account created: {created[0]} / {created[1]}  "
                  "(change the password after the first login)", file=sys.stderr, flush=True)
    auth = make_auth(cfg.mode, accounts)
    site = SiteSettings(cfg.data_dir / "site.json", {"support_email": cfg.support.get("email", "")})
    return AppState(cfg, engine, load_content(), auth, error, bundled, accounts=accounts, site=site)
