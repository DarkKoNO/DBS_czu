"""Exercise progress: data/progress.json in local mode, per account (data/app.db) in web mode."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Protocol


class ProgressStore(Protocol):
    def get(self) -> dict[str, dict[str, Any]]: ...
    def save(self, data: dict[str, dict[str, Any]]) -> None: ...


class FileProgress:
    """Local mode: one JSON file, saved automatically after every change."""

    _lock = threading.Lock()

    def __init__(self, path: Path):
        self.path = Path(path)

    def get(self) -> dict[str, dict[str, Any]]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data.get("exercises", {}) if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def save(self, data: dict[str, dict[str, Any]]) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"version": 1, "exercises": data}, ensure_ascii=False, indent=1),
                           encoding="utf-8")
            tmp.replace(self.path)


class AccountProgress:
    """Web mode: the progress of the logged-in account (table progress in data/app.db)."""

    def __init__(self, store, user_id: int):
        self.store = store
        self.user_id = user_id

    def get(self) -> dict[str, dict[str, Any]]:
        return self.store.progress(self.user_id)

    def save(self, data: dict[str, dict[str, Any]]) -> None:
        self.store.save_progress(self.user_id, data)


class StorageProgress:
    """NiceGUI app.storage.user (per browser); not used since web mode has accounts."""

    def __init__(self, storage: dict):
        self.storage = storage

    def get(self) -> dict[str, dict[str, Any]]:
        return dict(self.storage.get("progress", {}))

    def save(self, data: dict[str, dict[str, Any]]) -> None:
        self.storage["progress"] = data


class Progress:
    def __init__(self, store: ProgressStore):
        self.store = store

    def solved(self, exercise_id: str) -> bool:
        return bool(self.store.get().get(exercise_id, {}).get("solved"))

    def solved_ids(self) -> set[str]:
        return {k for k, v in self.store.get().items() if v.get("solved")}

    def last_sql(self, exercise_id: str) -> str:
        return self.store.get().get(exercise_id, {}).get("sql", "")

    def record(self, exercise_id: str, sql: str, solved: bool) -> None:
        data = self.store.get()
        entry = data.get(exercise_id, {})
        entry["sql"] = sql
        entry["solved"] = bool(entry.get("solved")) or solved
        entry["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
        data[exercise_id] = entry
        self.store.save(data)

    def clear(self) -> None:
        self.store.save({})

    def export_json(self) -> str:
        return json.dumps({"version": 1, "exercises": self.store.get()}, ensure_ascii=False, indent=1)

    def import_json(self, text: str) -> int:
        data = json.loads(text)
        exercises = data.get("exercises") if isinstance(data, dict) else None
        if not isinstance(exercises, dict):
            raise ValueError("not a SQL Trainer progress file")
        merged = self.store.get()
        merged.update({str(k): dict(v) for k, v in exercises.items() if isinstance(v, dict)})
        self.store.save(merged)
        return len(exercises)
