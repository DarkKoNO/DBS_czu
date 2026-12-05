"""Settings the administrator changes in the app (Settings page) and that must survive an update.

data/site.json (the data folder is kept by updates and is the Docker volume), e.g.
    {"support_email": "admin@example.com"}
config.toml / environment give the default: [support] email, SQLTRAINER_SUPPORT_EMAIL.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

_lock = threading.Lock()


class SiteSettings:
    def __init__(self, path: Path, defaults: dict[str, Any] | None = None):
        self.path = Path(path)
        self.defaults = dict(defaults or {})

    def _read(self) -> dict[str, Any]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def get(self, key: str, default: Any = None) -> Any:
        data = self._read()
        if key in data:
            return data[key]
        return self.defaults.get(key, default)

    def set(self, key: str, value: Any) -> None:
        with _lock:
            data = self._read()
            data[key] = value
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(self.path)
