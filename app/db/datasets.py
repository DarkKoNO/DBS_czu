"""Sample datasets: one folder per dataset in app/db/datasets/<name>/.

    dataset.yaml     order, title {en, cs}, description {en, cs}
    sqlite.sql       structure for SQLite
    postgres.sql     structure for PostgreSQL
    data.sql         INSERT statements (common for both engines)
    erd_layout.yaml  default positions of the tables in the data model: `table: [x, y]` (optional; written by
                     the administrator's layout editor; in web mode the editor saves to
                     data/erd_layouts/<name>.yaml, which then wins – the image's files are replaced on update)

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
OVERRIDE_DIR = Path(__file__).resolve().parents[2] / "data" / "erd_layouts"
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

    def layout_path(self, web: bool = False) -> Path:
        return OVERRIDE_DIR / f"{self.name}.yaml" if web else self.dir / "erd_layout.yaml"

    def layout(self) -> dict[str, list[int]]:
        """Default positions {table: [x, y]} (the web override first). The old form {x: .., y: ..} works too."""
        for path in (self.layout_path(web=True), self.layout_path()):
            if not path.exists():
                continue
            try:
                raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                continue
            out = {}
            for name, v in raw.items() if isinstance(raw, dict) else []:
                try:
                    x, y = (v["x"], v["y"]) if isinstance(v, dict) else v
                    out[str(name).lower()] = [int(x), int(y)]
                except (KeyError, TypeError, ValueError):
                    pass
            return out
        return {}

    def save_layout(self, positions: dict, web: bool = False) -> Path:
        """Write the default layout (local mode: the dataset folder, web mode: data/erd_layouts)."""
        pos = {str(k).lower(): [int(v[0]), int(v[1])] for k, v in positions.items() if str(k).lower() in self.tables}
        x0 = min((p[0] for p in pos.values()), default=0)
        y0 = min((p[1] for p in pos.values()), default=0)
        lines = ["# Default positions of the tables in the data model: table: [x, y] (top-left corner).",
                 "# Written by the layout editor (Settings > Data model); tables without a position are placed",
                 "# automatically."]
        width = max((len(n) for n in pos), default=0) + 1
        for name in self.tables:
            if name in pos:
                lines.append(f"{name + ':':<{width}} [{pos[name][0] - x0}, {pos[name][1] - y0}]")
        path = self.layout_path(web)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path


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

