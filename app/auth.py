"""Authentication interface. Step 1: only NoAuth (local user / anonymous browser id)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Protocol


@dataclass
class User:
    id: str
    name: str
    is_admin: bool


class AuthProvider(Protocol):
    def current_user(self, storage: dict) -> User: ...


class NoAuth:
    """local: one user 'local' (admin); web: every browser gets its own anonymous id."""

    def __init__(self, mode: str, admins: list[str] | None = None):
        self.mode = mode
        self.admins = set(admins or [])

    def current_user(self, storage: dict) -> User:
        if self.mode == "local":
            return User("local", "local", True)
        uid = storage.get("user_id")
        if not uid:
            uid = uuid.uuid4().hex
            storage["user_id"] = uid
        return User(uid, "anonymous", uid in self.admins)


def make_auth(provider: str, mode: str, admins: list[str]) -> AuthProvider:
    if provider in ("none", "", None):
        return NoAuth(mode, admins)
    raise ValueError(f"auth provider {provider!r} is not implemented yet (use 'none')")
