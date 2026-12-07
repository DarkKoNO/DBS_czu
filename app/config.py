"""Configuration: defaults in code, overridden by config.toml, overridden by SQLTRAINER_* env variables."""
from __future__ import annotations

import copy
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.toml"
SECRETS_PATH = ROOT / "secrets.toml"

DEFAULTS: dict[str, Any] = {
    "mode": "local",
    "server": {"host": "127.0.0.1", "port": 8080, "open_browser": True, "exit_on_browser_close": True,
               "storage_secret": ""},
    "ui": {"default_language": "cs", "font_scale": 1.0},
    "database": {
        "engine": "bundled",          # "bundled" (PostgreSQL bundled with the app) | "sqlite" | "postgres" (external)
        "sqlite_path": "data/cinema.db",
        "bundled_port": 54329,        # first port tried; then the next 10 (app/db/bundled.py)
        "bundled_start_timeout_s": 30,
        "pg_host": "",
        "pg_port": 5432,
        "pg_database": "",
        "pg_user": "",
        "pg_schema": "sql_trainer",
    },
    "limits": {"query_timeout_s": 5, "max_rows": 500, "copies_cleanup_interval_h": 6},
    "auth": {"provider": "password"},
    "support": {"email": ""},
}


def _merge(base: dict, extra: dict) -> dict:
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _merge(base[key], value)
        else:
            base[key] = value
    return base


def _coerce(text: str, like: Any) -> Any:
    if isinstance(like, bool):
        return text.strip().lower() in ("1", "true", "yes", "on")
    if isinstance(like, int):
        return int(text)
    if isinstance(like, float):
        return float(text)
    if isinstance(like, list):
        return [x.strip() for x in text.split(",") if x.strip()]
    return text


def _apply_env(data: dict, env: dict[str, str]) -> dict[tuple[str, ...], tuple[Any, Any]]:
    """Override values by SQLTRAINER_* variables. Returns {path: (value from the file / default, value from
    the environment)}, so that save() does not write the environment into config.toml."""
    overrides: dict[tuple[str, ...], tuple[Any, Any]] = {}
    if "SQLTRAINER_MODE" in env:
        overrides[("mode",)] = (data["mode"], env["SQLTRAINER_MODE"])
        data["mode"] = env["SQLTRAINER_MODE"]
    for section, values in data.items():
        if not isinstance(values, dict):
            continue
        for key, value in values.items():
            name = f"SQLTRAINER_{section}_{key}".upper()
            if name in env:
                values[key] = _coerce(env[name], value)
                overrides[(section, key)] = (value, values[key])
    return overrides


@dataclass
class Config:
    data: dict = field(default_factory=lambda: copy.deepcopy(DEFAULTS))
    pg_password: str = ""
    path: Path = CONFIG_PATH
    env_overrides: dict = field(default_factory=dict)   # {path: (file value, environment value)}

    # --- convenient accessors
    @property
    def mode(self) -> str:
        return self.data["mode"]

    @property
    def is_web(self) -> bool:
        """mode = "web": more users are forced by the configuration (cannot be switched off in the app).
        Otherwise the administrator switches them on and off in Settings (AppState.multi_user)."""
        return self.mode == "web"

    @property
    def in_docker(self) -> bool:
        """Running in the Docker image (set by the Dockerfile): no SQLite fallback, files only in data/."""
        return os.environ.get("SQLTRAINER_DOCKER") == "1"

    @property
    def server(self) -> dict:
        return self.data["server"]

    @property
    def ui(self) -> dict:
        return self.data["ui"]

    @property
    def database(self) -> dict:
        return self.data["database"]

    @property
    def limits(self) -> dict:
        return self.data["limits"]

    @property
    def auth(self) -> dict:
        return self.data["auth"]

    @property
    def support(self) -> dict:
        return self.data["support"]

    def resolve(self, relative: str) -> Path:
        """Path from config, relative to the project root."""
        p = Path(relative)
        return p if p.is_absolute() else ROOT / p

    @property
    def data_dir(self) -> Path:
        return ROOT / "data"

    def save(self) -> None:
        """Write the current values to config.toml (the password is never written there). A value that only
        comes from an environment variable (e.g. the port of a preview server) keeps its value from the file;
        a value changed in the application since the start is written."""
        data = copy.deepcopy(self.data)
        for path, (file_value, env_value) in self.env_overrides.items():
            *sections, key = path
            target = data
            for section in sections:
                target = target[section]
            if target.get(key) == env_value:
                target[key] = file_value
        self.path.write_text(dump_toml(data), encoding="utf-8")

    def save_password(self, password: str) -> None:
        self.pg_password = password
        SECRETS_PATH.write_text(dump_toml({"database": {"pg_password": password}}), encoding="utf-8")


def load_config(path: Path = CONFIG_PATH, env: dict[str, str] | None = None) -> Config:
    env = dict(os.environ) if env is None else env
    data = copy.deepcopy(DEFAULTS)
    if path.exists():
        with path.open("rb") as f:
            _merge(data, tomllib.load(f))
    overrides = _apply_env(data, env)
    password = env.get("SQLTRAINER_PG_PASSWORD", "")
    if not password and SECRETS_PATH.exists():
        with SECRETS_PATH.open("rb") as f:
            password = tomllib.load(f).get("database", {}).get("pg_password", "")
    if data["mode"] not in ("local", "web"):
        raise ValueError(f"config.toml: mode must be 'local' or 'web', not {data['mode']!r}")
    return Config(data=data, pg_password=password, path=path, env_overrides=overrides)


# ------------------------------------------------------------------ tiny TOML writer
def _toml_value(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, list):
        return "[" + ", ".join(_toml_value(x) for x in v) + "]"
    s = str(v).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{s}"'


def dump_toml(data: dict) -> str:
    lines = ["# SQL Trainer configuration (written by the Settings page)."]
    for key, value in data.items():
        if not isinstance(value, dict):
            lines.append(f"{key} = {_toml_value(value)}")
    for key, value in data.items():
        if isinstance(value, dict):
            lines.append("")
            lines.append(f"[{key}]")
            for k, v in value.items():
                lines.append(f"{k} = {_toml_value(v)}")
    return "\n".join(lines) + "\n"
