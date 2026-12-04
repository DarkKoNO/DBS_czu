"""Sample datasets: one folder per dataset in app/db/datasets/<name>/.

    dataset.yaml     order, title {en, cs}, description {en, cs}
    sqlite.sql       structure for SQLite
    postgres.sql     structure for PostgreSQL
    data.sql         INSERT statements (common for both engines)
    erd_layout.yaml  positions of the tables in the data model (optional)

A new dataset = a new folder; no Python needed. The tables of a dataset are the CREATE TABLE statements
of its sqlite.sql.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

DATASETS_DIR = Path(__file__).resolve().parent / "datasets"
_CREATE = re.compile(r"^\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?\"?(\w+)", re.I | re.M)


@dataclass
class Dataset:
    name: str
    dir: Path
    order: int = 100
    title: dict = field(default_factory=dict)
    description: dict = field(default_factory=dict)
    tables: list[str] = field(default_factory=list)

    def text(self, key: str, lang: str) -> str:
        value = getattr(self, key) or {}
        return value.get(lang) or value.get("en") or self.name

    def schema(self, engine: str) -> str:
        return (self.dir / f"{engine}.sql").read_text(encoding="utf-8")

    def data(self) -> str:
        path = self.dir / "data.sql"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def layout(self) -> dict:
        path = self.dir / "erd_layout.yaml"
        try:
            return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            return {}


@lru_cache(maxsize=1)
def load() -> dict[str, Dataset]:
    """All datasets, in their order."""
    found = []
    for d in sorted(DATASETS_DIR.iterdir()) if DATASETS_DIR.is_dir() else []:
        if not (d / "sqlite.sql").exists():
            continue
        try:
            meta = yaml.safe_load((d / "dataset.yaml").read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            meta = {}
        tables = [t.lower() for t in _CREATE.findall((d / "sqlite.sql").read_text(encoding="utf-8"))]
        found.append(Dataset(d.name, d, int(meta.get("order", 100)), meta.get("title") or {},
                             meta.get("description") or {}, tables))
    found.sort(key=lambda ds: (ds.order, ds.name))
    return {ds.name: ds for ds in found}


def names() -> list[str]:
    return list(load())


def _chosen(selected: list[str] | None) -> list[Dataset]:
    all_ = load()
    if selected is None:
        return list(all_.values())
    unknown = [n for n in selected if n not in all_]
    if unknown:
        raise ValueError(f"unknown dataset(s): {', '.join(unknown)}")
    return [ds for ds in all_.values() if ds.name in selected]


def schema_script(engine: str, selected: list[str] | None = None) -> str:
    """Structure of the selected datasets (None = all) for 'sqlite' or 'postgres'."""
    return "\n\n".join(ds.schema(engine) for ds in _chosen(selected))


def data_script(selected: list[str] | None = None) -> str:
    return "\n\n".join(ds.data() for ds in _chosen(selected))


def erd_layout() -> dict:
    out: dict = {}
    for ds in load().values():
        out.update(ds.layout())
    return out
