"""Application-wide services: configuration, database engine, content."""
from __future__ import annotations

import os
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import tables
from .accounts import AccountStore
from .auth import AuthProvider, make_auth
from .site_settings import SiteSettings
from .config import Config, load_config
from .content.loader import load_content
from .content.model import Content
from .db.engine import Engine


def build_engine(cfg: Config) -> Engine:
    db = cfg.database
    limits = cfg.limits
    if db["engine"] == "postgres":
        from .db.postgres_engine import PostgresEngine
        engine = PostgresEngine(host=db["pg_host"], port=int(db["pg_port"]), database=db["pg_database"],
                                user=db["pg_user"], password=cfg.pg_password, schema=db["pg_schema"],
                                timeout_s=limits["query_timeout_s"], max_rows=limits["max_rows"])
        if not engine.is_initialized():
            engine.initialize()
        return engine
    from .db.sqlite_engine import SQLiteEngine
    # local mode: throw-away copies (transaction console) go to the system temp folder, not to data/, which
    # may be inside a OneDrive folder (OneDrive locks freshly written files: WinError 32, delays)
    scratch = None if cfg.is_web else Path(tempfile.gettempdir()) / "SQLTrainer" / "scratch"
    return SQLiteEngine(cfg.resolve(db["sqlite_path"]), cfg.data_dir / "sandboxes",
                        timeout_s=limits["query_timeout_s"], max_rows=limits["max_rows"],
                        restricted=cfg.is_web, scratch_dir=scratch)


@dataclass
class AppState:
    config: Config
    engine: Engine
    content: Content
    auth: AuthProvider
    engine_error: str | None = None
    accounts: AccountStore | None = None          # web mode: user accounts (data/app.db)
    site: SiteSettings | None = None              # settings changed in the app (data/site.json)
    extra: dict = field(default_factory=dict)

    def reload_content(self) -> None:
        self.content = load_content()

    def switch_engine(self, engine: Engine) -> None:
        self.engine = engine
        self.engine_error = None
        tables.clear_cache()


def create_state(cfg: Config | None = None) -> AppState:
    cfg = cfg or load_config()
    error = None
    try:
        engine = build_engine(cfg)
    except Exception as e:          # e.g. PostgreSQL not reachable -> fall back to SQLite
        error = f"{cfg.database['engine']}: {e}"
        fallback = Config(data={**cfg.data, "database": {**cfg.database, "engine": "sqlite"}},
                          pg_password=cfg.pg_password, path=cfg.path)
        engine = build_engine(fallback)
    accounts = None
    if cfg.is_web:
        accounts = AccountStore(cfg.data_dir / "app.db")
        created = accounts.ensure_admin(os.environ.get("SQLTRAINER_ADMIN_USER", ""),
                                        os.environ.get("SQLTRAINER_ADMIN_PASSWORD", ""))
        if created:
            print(f"First administrator account created: {created[0]} / {created[1]}  "
                  "(change the password after the first login)", file=sys.stderr, flush=True)
    auth = make_auth(cfg.mode, accounts)
    if cfg.is_web and hasattr(engine, "cleanup_sandboxes"):
        # the databases of existing accounts stay; old scratch copies and orphans are removed
        engine.cleanup_sandboxes(cfg.limits.get("sandbox_max_age_days", 30),
                                 keep=lambda name: name == "local" or name.startswith("u") and name[1:].isdigit())
    site = SiteSettings(cfg.data_dir / "site.json", {"support_email": cfg.support.get("email", "")})
    return AppState(cfg, engine, load_content(), auth, error, accounts=accounts, site=site)
