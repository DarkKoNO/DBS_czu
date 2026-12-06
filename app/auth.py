"""Authentication: one user works without login, more users (AppState.multi_user) log in to accounts."""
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
    """One user with every right, no login: 'local', or - after more users were switched off again - the
    administrator who switched them off (their account data are used)."""

    requires_login = False

    def __init__(self, user: User = LOCAL_USER):
        self.user = user

    def current_user(self, storage: dict) -> User:
        return self.user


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


def make_auth(multi_user: bool, store: AccountStore | None, single_account: int | None = None) -> AuthProvider:
    if multi_user:
        if store is None:
            raise ValueError("more users need the account store")
        return PasswordAuth(store)
    acc = store.get(single_account) if store is not None and single_account else None
    if acc is not None:
        return NoAuth(User(f"u{acc.id}", acc.display, "admin", acc.id))
    return NoAuth()
