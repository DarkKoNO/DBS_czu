"""Czech collation for SQLite (behaves like PostgreSQL with the ICU collation cs-CZ).

Rules (ČSN 97 6030, simplified):
- č, ř, š, ž and the digraph ch are separate letters (č after c, ch after h, ...),
- other diacritics (á, é, ě, í, ó, ú, ů, ý, ď, ť, ň, ü, ...) only decide when the words are otherwise equal,
- lower case before upper case, spaces and punctuation before digits, digits before letters.
"""
from __future__ import annotations

import unicodedata
from functools import lru_cache

_ALPHABET = ["a", "b", "c", "č", "d", "e", "f", "g", "h", "ch", "i", "j", "k", "l", "m",
             "n", "o", "p", "q", "r", "ř", "s", "š", "t", "u", "v", "w", "x", "y", "z", "ž"]
_RANK = {letter: 1000 + i for i, letter in enumerate(_ALPHABET)}
_PRIMARY_ACCENTED = {"č", "ř", "š", "ž"}


def _letter(ch: str) -> tuple[str, int]:
    """(base letter, accent weight) of a lower-case character."""
    if ch in _PRIMARY_ACCENTED:
        return ch, 0
    decomposed = unicodedata.normalize("NFD", ch)
    base = decomposed[0]
    accent = sum(ord(c) for c in decomposed[1:])
    return base, accent


@lru_cache(maxsize=20000)
def sort_key(text: str) -> tuple:
    primary: list[int] = []
    secondary: list[int] = []
    tertiary: list[int] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        low = ch.lower()
        if low == "c" and i + 1 < n and text[i + 1].lower() == "h":
            primary.append(_RANK["ch"])
            secondary.append(0)
            tertiary.append(0 if ch.islower() else 1)
            i += 2
            continue
        base, accent = _letter(low)
        if base in _RANK:
            weight = _RANK[base]
        elif base.isdigit():
            weight = 500 + int(base) if base in "0123456789" else 600
        elif base.isspace():
            weight = 1
        elif not base.isalnum():
            weight = 10 + (ord(base) % 400)       # punctuation, before digits
        else:
            weight = 100000 + ord(base)           # other scripts after the Czech alphabet
        primary.append(weight)
        secondary.append(accent)
        tertiary.append(0 if ch == low else 1)
        i += 1
    return (tuple(primary), tuple(secondary), tuple(tertiary), text)


def compare(a: str, b: str) -> int:
    ka, kb = sort_key(a), sort_key(b)
    return (ka > kb) - (ka < kb)
