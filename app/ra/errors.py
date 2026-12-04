"""Errors of relational algebra expressions (shown to the student in their language)."""
from __future__ import annotations


class RAError(Exception):
    """key: i18n key (ra.err.*), pos: character offset in the source, params: values for the message."""

    def __init__(self, key: str, pos: int = 0, **params):
        super().__init__(key)
        self.key = key
        self.pos = pos
        self.params = params

    def where(self, src: str) -> tuple[int, int]:
        """(line, column), both from 1."""
        before = src[:self.pos]
        line = before.count("\n") + 1
        col = self.pos - (before.rfind("\n") + 1) + 1
        return line, col

    def message(self, src: str, t) -> str:
        """Full message; t(key, **params) is the translation function (i18n.t bound to a language)."""
        line, col = self.where(src)
        text = t(self.key, **self.params)
        return t("ra.err.at", line=line, col=col, message=text)

    def __str__(self) -> str:
        return f"{self.key} at {self.pos} {self.params}"
