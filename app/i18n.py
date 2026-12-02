"""UI translations: i18n/<lang>.yaml (key -> text). A new language = a new file."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

I18N_DIR = Path(__file__).resolve().parent.parent / "i18n"
FALLBACK = "en"


@lru_cache(maxsize=None)
def _load(lang: str) -> dict[str, str]:
    path = I18N_DIR / f"{lang}.yaml"
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {str(k): str(v) for k, v in data.items()}


def languages() -> list[str]:
    return sorted(p.stem for p in I18N_DIR.glob("*.yaml"))


def language_name(lang: str) -> str:
    return _load(lang).get("language.name", lang)


def t(key: str, lang: str, **params) -> str:
    text = _load(lang).get(key) or _load(FALLBACK).get(key) or key
    if params:
        try:
            return text.format(**params)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def reload() -> None:
    _load.cache_clear()
