"""Switching more users on and off (Settings, administrator).

One user (the default): no login, the user "local" has every right.
More users: login to accounts (data/app.db), roles student / teacher / administrator.

Switching on for the first time creates the first administrator and gives them the data of the one user
(progress, my database, example copies). When accounts exist already (more users were on before), an
administrator logs in instead. Switching off keeps the accounts; the application then works without login
with the data of the administrator who switched it off. mode = "web" (config / environment, the NAS stack)
forces more users: then it cannot be switched off.
"""
from __future__ import annotations

import logging

from .accounts import Account, AccountError, AccountStore
from .progress import FileProgress
from .state import AppState

log = logging.getLogger("sqltrainer")

KEY_ON = "multi_user"
KEY_SINGLE = "single_user_account"


class UsersModeError(Exception):
    """A user-facing reason (i18n key) why more users cannot be switched on / off."""

    def __init__(self, key: str, **params):
        super().__init__(key)
        self.key = key
        self.params = params


def store(state: AppState) -> AccountStore:
    if state.accounts is None:
        state.accounts = AccountStore(state.config.data_dir / "app.db")
    return state.accounts


def has_accounts(state: AppState) -> bool:
    return (state.config.data_dir / "app.db").exists() and store(state).count() > 0


def check_engine(state: AppState) -> None:
    """More users need the users' SQL isolated (PostgreSQL: own roles; SQLite: own files)."""
    if not getattr(state.engine, "isolated", True):
        raise UsersModeError("users_mode.err.not_isolated", reason=getattr(state.engine, "isolation_problem", ""))


def enable_first(state: AppState, username: str, email: str, password: str, full_name: str = "") -> Account:
    """No account yet: create the first administrator, give them the one user's data, switch on."""
    check_engine(state)
    accounts = store(state)
    if accounts.count():
        raise UsersModeError("users_mode.err.accounts_exist")
    acc = accounts.create(username, password, role="admin", full_name=full_name, email=email, must_change=False)
    _move_single_user_data(state, acc)
    _switch(state, True)
    return acc


def enable_existing(state: AppState, username: str, password: str) -> Account:
    """Accounts exist (more users were on before): an active administrator switches on again."""
    check_engine(state)
    acc = store(state).authenticate(username, password)
    if acc.role != "admin":
        raise AccountError("users_mode.err.not_admin")
    _switch(state, True)
    return acc


def disable(state: AppState, admin: Account) -> None:
    """Back to one user without login, working with the data of `admin`. Accounts stay."""
    if state.config.is_web:
        raise UsersModeError("users_mode.err.forced")
    state.site.set(KEY_SINGLE, admin.id)
    _switch(state, False)


def _switch(state: AppState, on: bool) -> None:
    state.site.set(KEY_ON, on)
    state.apply_users()
    log.info("more users switched %s", "on" if on else "off")


def _move_single_user_data(state: AppState, acc: Account) -> None:
    """The one user's progress and databases go to the first administrator (best effort: a failure is
    logged, the data stay where they were and nothing is lost)."""
    accounts = store(state)
    single = state.auth.current_user({})            # "local", or an account used without login
    source_id = single.id if single is not None else "local"
    if single is not None and single.account_id is not None:
        data = accounts.progress(single.account_id)
    else:
        data = FileProgress(state.config.data_dir / "progress.json").get()
    if data and not accounts.progress(acc.id):
        accounts.save_progress(acc.id, data)
    try:
        state.engine.rename_user(source_id, f"u{acc.id}")
    except Exception:                               # noqa: BLE001 - the switch itself must not fail on it
        log.exception("moving the databases of %s to the first administrator failed", source_id)
