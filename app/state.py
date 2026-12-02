"""Application-wide services: configuration, database engine, content."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import tables
from .auth import AuthProvider, make_auth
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
    return SQLiteEngine(cfg.resolve(db["sqlite_path"]), cfg.data_dir / "sandboxes",
                        timeout_s=limits["query_timeout_s"], max_rows=limits["max_rows"],
                        restricted=cfg.is_web)


@dataclass
class AppState:
    config: Config
    engine: Engine
    content: Content
    auth: AuthProvider
    engine_error: str | None = None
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
    auth = make_auth(cfg.auth["provider"], cfg.mode, cfg.auth.get("admins", []))
    if cfg.is_web and hasattr(engine, "cleanup_sandboxes"):
        engine.cleanup_sandboxes(cfg.limits.get("sandbox_max_age_days", 30))
    return AppState(cfg, engine, load_content(), auth, error)
