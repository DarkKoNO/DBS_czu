"""Settings → More users: switch login and accounts on / off, access from other computers (administrator)."""
from __future__ import annotations

from nicegui import app, run, ui

from .. import users_mode
from ..accounts import AccountError
from ..auth import PasswordAuth
from ..errors import notify_error
from ..state import AppState

LOOPBACK = ("127.0.0.1", "localhost", "::1")


def users_section(ctx, state: AppState) -> None:
    if state.multi_user:
        _on(ctx, state)
    else:
        _off(ctx, state)


def _message(ctx, e: Exception) -> str:
    return ctx.t(e.key, **getattr(e, "params", {}))


def _on(ctx, state: AppState) -> None:
    ui.label(ctx.t("users_mode.on_info")).classes("text-sm text-grey-8")
    cfg = state.config
    if cfg.is_web:
        ui.label(ctx.t("users_mode.forced")).classes("text-xs text-grey-7")
    else:
        async def switch_off() -> None:
            acc = state.accounts.get(ctx.user.account_id) if ctx.user.account_id else None
            if acc is None:
                return
            try:
                await run.io_bound(users_mode.disable, state, acc)
            except users_mode.UsersModeError as e:
                ui.notify(_message(ctx, e), type="negative")
                return
            except Exception as e:                       # noqa: BLE001 - shown with a code
                notify_error(ctx, "E2009", "users_mode.off_failed", error=str(e))
                return
            ui.navigate.to("/settings")

        from .settings_page import confirm
        ui.button(ctx.t("users_mode.switch_off"), icon="person_off",
                  on_click=lambda: confirm(ctx, ctx.t("users_mode.switch_off_confirm"), switch_off)) \
            .props("outline no-caps")
    if not cfg.in_docker:
        _network(ctx, state)


def _network(ctx, state: AppState) -> None:
    """Listening on all network interfaces (a Windows server): other computers can open the application."""
    cfg = state.config
    ui.separator()
    on = cfg.server.get("host") not in LOOPBACK

    def change(e) -> None:
        cfg.server["host"] = "0.0.0.0" if e.value else "127.0.0.1"
        try:
            cfg.save()
        except OSError as ex:
            notify_error(ctx, "E2010", "users_mode.network_failed", error=str(ex))
            return
        ui.notify(ctx.t("users_mode.network_saved"), type="info", multi_line=True)

    ui.switch(ctx.t("users_mode.network"), value=on, on_change=change)
    ui.label(ctx.t("users_mode.network_info", port=cfg.server.get("port"))).classes("text-xs text-grey-7")


def _off(ctx, state: AppState) -> None:
    ui.label(ctx.t("users_mode.off_info")).classes("text-sm text-grey-8")
    if not getattr(state.engine, "isolated", True):
        ui.label(ctx.t("users_mode.err.not_isolated", reason=getattr(state.engine, "isolation_problem", ""))) \
            .classes("text-negative text-sm")
        return
    existing = users_mode.has_accounts(state)
    with ui.column().classes("gap-2"):
        if existing:
            ui.label(ctx.t("users_mode.existing")).classes("text-sm")
        else:
            ui.label(ctx.t("users_mode.first_admin")).classes("text-sm font-medium")
        props = "outlined dense"
        username = ui.input(ctx.t("login.username") if existing else ctx.t("users.username") + " *") \
            .props(props + " autocomplete=username").classes("w-80 max-w-full")
        full_name = email = again = None
        if not existing:
            full_name = ui.input(ctx.t("users.full_name")).props(props).classes("w-80 max-w-full")
            email = ui.input(ctx.t("users.email") + " *").props(props + " autocomplete=email") \
                .classes("w-80 max-w-full")
        password = ui.input(ctx.t("login.password") + " *", password=True, password_toggle_button=True) \
            .props(props + (" autocomplete=current-password" if existing else " autocomplete=new-password")) \
            .classes("w-80 max-w-full")
        if not existing:
            again = ui.input(ctx.t("account.new_again") + " *", password=True, password_toggle_button=True) \
                .props(props + " autocomplete=new-password").classes("w-80 max-w-full")
            ui.label(ctx.t("account.rules")).classes("text-xs text-grey-7")
        message = ui.label("").classes("text-negative text-sm")

        async def switch_on() -> None:
            if again is not None and password.value != again.value:
                message.text = ctx.t("account.mismatch")
                return
            try:
                if existing:
                    acc = await run.io_bound(users_mode.enable_existing, state, username.value or "",
                                             password.value or "")
                else:
                    acc = await run.io_bound(users_mode.enable_first, state, username.value or "",
                                             email.value or "", password.value or "", full_name.value or "")
            except (AccountError, users_mode.UsersModeError) as e:
                message.text = _message(ctx, e)
                return
            except Exception as e:                       # noqa: BLE001 - shown with a code
                notify_error(ctx, "E2008", "users_mode.failed", error=str(e))
                return
            PasswordAuth.login(app.storage.user, acc)     # the one who switched it on stays logged in
            ui.navigate.to("/settings")

        ui.button(ctx.t("users_mode.switch_on"), icon="group", on_click=switch_on).props("unelevated no-caps")
