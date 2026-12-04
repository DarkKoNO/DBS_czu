"""Authentication: local mode has one user without login, web mode requires an account (app.accounts)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .accounts import Account, AccountStore

SESSION_ID = "account_id"            # keys in app.storage.user
SESSION_TOKEN = "account_token"


@dataclass
class User:
    id: str                          # sandbox name: "local" or "u<account id>"
    name: str
    role: str = "student"            # student | teacher | admin
    account_id: int | None = None
    must_change: bool = False

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_teacher(self) -> bool:
        return self.role in ("teacher", "admin")


LOCAL_USER = User("local", "local", "admin")


class AuthProvider(Protocol):
    requires_login: bool

    def current_user(self, storage: dict) -> User | None: ...


class NoAuth:
    """Local mode: one user 'local' with every right, no login."""

    requires_login = False

    def current_user(self, storage: dict) -> User:
        return LOCAL_USER


def user_of(acc: Account) -> User:
    return User(f"u{acc.id}", acc.display, acc.role, acc.id, acc.must_change)


class PasswordAuth:
    """Web mode: accounts in data/app.db; the browser storage keeps the account id and session token."""

    requires_login = True

    def __init__(self, store: AccountStore):
        self.store = store

    def current_user(self, storage: dict) -> User | None:
        acc = self.store.session_account(storage.get(SESSION_ID), storage.get(SESSION_TOKEN))
        return user_of(acc) if acc else None

    @staticmethod
    def login(storage: dict, acc: Account) -> None:
        storage[SESSION_ID] = acc.id
        storage[SESSION_TOKEN] = acc.token

    @staticmethod
    def logout(storage: dict) -> None:
        storage.pop(SESSION_ID, None)
        storage.pop(SESSION_TOKEN, None)


def make_auth(mode: str, store: AccountStore | None) -> AuthProvider:
    if mode == "web":
        if store is None:
            raise ValueError("web mode needs the account store")
        return PasswordAuth(store)
    return NoAuth()
