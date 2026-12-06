"""More users: login, own account (e-mail, password change) and user management.

/login     login form (no menu); login name or e-mail; after a login with a generated password the user must
           set a new one
/account   own account: name, e-mail, role, teacher, password change (forced when must_change)
/students  teachers (and admins): their own students with their progress; add students (they get this teacher),
           CSV import, edit, new password, block
/users     admins: all accounts; add, edit (role, teacher), reset password, block, delete, CSV import
"""
from __future__ import annotations

import csv
import io
from urllib.parse import quote

from nicegui import app, run, ui

from .. import i18n
from ..accounts import ROLES, AccountError, AccountStore, passwords_csv
from ..auth import PasswordAuth
from ..errors import notify_error
from ..state import AppState
from .layout import frame
from .settings_page import confirm, section

# keys in the browser storage that belong to the logged-in person (cleared at logout, the lab computers
# are shared); language, font size and dark mode stay
PERSONAL_KEYS = ("playground_sql", "playground_ra", "playground_db", "erd_pos")


def safe_next(target: str | None) -> str:
    """Only a path on this site (no //host, no scheme) is a valid target after the login."""
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return "/"
    return target


def logout(storage: dict) -> None:
    PasswordAuth.logout(storage)
    for k in PERSONAL_KEYS:
        storage.pop(k, None)


def _lang(state: AppState) -> str:
    lang = app.storage.user.get("lang") or state.config.ui.get("default_language", "cs")
    return lang if lang in i18n.languages() else i18n.FALLBACK


def _err(e: AccountError, lang: str) -> str:
    return i18n.t(e.key, lang, **e.params)


# ------------------------------------------------------------------ /login
def login_page(state: AppState, next_url: str, client: str) -> None:
    lang = _lang(state)
    t = lambda key, **p: i18n.t(key, lang, **p)          # noqa: E731
    ui.page_title(f"{t('login.title')} – {t('app.title')}")
    ui.colors(primary="#1F4E79", secondary="#2E75B6", accent="#C55A11")
    ui.dark_mode(bool(app.storage.user.get("dark", False)))
    store: AccountStore = state.accounts
    with ui.column().classes("w-full items-center pt-16 px-4"):
        with ui.card().classes("w-96 max-w-full gap-3 p-6"):
            with ui.row().classes("w-full items-center no-wrap"):
                ui.label(t("app.title")).classes("text-lg font-bold text-primary")
                ui.space()

                def set_lang(e) -> None:
                    if e.value and e.value != lang:
                        app.storage.user["lang"] = e.value
                        ui.navigate.reload()
                ui.toggle({x: x.upper() for x in i18n.languages()}, value=lang, on_change=set_lang) \
                    .props("dense flat size=sm")
            ui.label(t("login.title")).classes("text-xl")
            name = ui.input(t("login.username")).props("outlined autofocus autocomplete=username") \
                .classes("w-full")
            password = ui.input(t("login.password"), password=True, password_toggle_button=True) \
                .props("outlined autocomplete=current-password").classes("w-full")
            message = ui.label("").classes("text-negative text-sm")

            async def go() -> None:
                if not name.value or not password.value:
                    message.text = t("login.fill_in")
                    return
                try:
                    acc = await run.io_bound(store.authenticate, name.value, password.value, client)
                except AccountError as e:
                    message.text = _err(e, lang)
                    password.value = ""
                    return
                PasswordAuth.login(app.storage.user, acc)
                ui.navigate.to("/account?first=1" if acc.must_change else safe_next(next_url))

            password.on("keydown.enter", go)
            name.on("keydown.enter", lambda: password.run_method("focus"))
            ui.button(t("login.submit"), icon="login", on_click=go).props("unelevated no-caps").classes("w-full")
            ui.label(t("login.help")).classes("text-xs text-grey-7")


# ------------------------------------------------------------------ /account
def password_form(ctx, *, force: bool) -> None:
    store: AccountStore = ctx.state.accounts
    if force:
        ui.label(ctx.t("account.must_change")).classes("text-warning font-medium")
    old = ui.input(ctx.t("account.old_password"), password=True, password_toggle_button=True) \
        .props("outlined dense autocomplete=current-password").classes("w-80 max-w-full")
    new = ui.input(ctx.t("account.new_password"), password=True, password_toggle_button=True) \
        .props("outlined dense autocomplete=new-password").classes("w-80 max-w-full")
    again = ui.input(ctx.t("account.new_again"), password=True, password_toggle_button=True) \
        .props("outlined dense autocomplete=new-password").classes("w-80 max-w-full")
    ui.label(ctx.t("account.rules")).classes("text-xs text-grey-7")
    message = ui.label("").classes("text-negative text-sm")

    async def change() -> None:
        if new.value != again.value:
            message.text = ctx.t("account.mismatch")
            return
        try:
            acc = await run.io_bound(store.change_own_password, ctx.user.account_id, old.value or "", new.value or "")
        except AccountError as e:
            message.text = _err(e, ctx.lang)
            return
        PasswordAuth.login(app.storage.user, acc)          # the new session token (other browsers log out)
        old.value = new.value = again.value = ""
        message.text = ""
        ui.notify(ctx.t("account.changed"), type="positive")
        if force:
            ui.navigate.to("/")

    again.on("keydown.enter", change)
    ui.button(ctx.t("account.change"), icon="key", on_click=change).props("unelevated no-caps")


async def account_page(state: AppState) -> None:
    name = i18n.t("account.title", _lang(state))
    with frame(state, active="account", crumbs=[name], title=name) as ctx:
        ui.html(f"<h1>{ctx.t('account.title')}</h1>", sanitize=False)
        store: AccountStore = state.accounts
        acc = store.get(ctx.user.account_id)
        teacher = store.get(acc.teacher_id) if acc.teacher_id else None
        with section(ctx.t("account.info")):
            rows = [(ctx.t("users.username"), acc.username), (ctx.t("users.full_name"), acc.full_name),
                    (ctx.t("users.role"), ctx.t(f"role.{acc.role}"))]
            if acc.role == "student":
                rows.append((ctx.t("users.teacher"), f"{teacher.display} ({teacher.email or teacher.username})"
                             if teacher else ""))
            rows.append((ctx.t("users.last_login"), acc.last_login or ""))
            for k, v in rows:
                with ui.row().classes("gap-2"):
                    ui.label(k + ":").classes("font-medium w-40")
                    ui.label(v or "–")
            if not acc.email:
                ui.label(ctx.t("account.email_missing")).classes("text-warning font-medium")
            with ui.row().classes("items-start gap-2"):
                email = ui.input(ctx.t("users.email") + " *", value=acc.email) \
                    .props("outlined dense autocomplete=email").classes("w-80 max-w-full")
                message = ui.label("").classes("text-negative text-sm")

                async def save_email() -> None:
                    if not (email.value or "").strip():
                        message.text = ctx.t("accounts.err.email_required")
                        return
                    try:
                        await run.io_bound(lambda: store.update(acc.id, email=email.value or ""))
                    except AccountError as e:
                        message.text = _err(e, ctx.lang)
                        return
                    message.text = ""
                    ui.notify(ctx.t("account.email_saved"), type="positive")

                ui.button(ctx.t("users.save"), icon="save", on_click=save_email).props("outline no-caps")
            ui.button(ctx.t("account.logout"), icon="logout", on_click=lambda: ui.navigate.to("/logout")) \
                .props("outline no-caps")
        with section(ctx.t("account.password")):
            password_form(ctx, force=acc.must_change)


# ------------------------------------------------------------------ /users
def _teacher_options(ctx) -> dict[int, str]:
    return {t.id: f"{t.display} ({t.username})" for t in ctx.state.accounts.teachers()}


def _user_dialog(ctx, acc=None, on_done=None, *, mine: bool = False) -> None:
    """Add (acc None) or edit an account. mine: a teacher's own students (role student, the teacher is the
    current user); otherwise an administrator (role and teacher can be chosen)."""
    store: AccountStore = ctx.state.accounts
    with ui.dialog() as dialog, ui.card().classes("w-[28rem] max-w-full gap-2"):
        title = "users.edit_title" if acc else ("students.add_title" if mine else "users.add_title")
        ui.label(ctx.t(title)).classes("text-lg font-medium")
        username = ui.input(ctx.t("users.username") + " *", value=acc.username if acc else "") \
            .props("outlined dense" + (" readonly" if acc else "")).classes("w-full")
        full_name = ui.input(ctx.t("users.full_name"), value=acc.full_name if acc else "") \
            .props("outlined dense").classes("w-full")
        email = ui.input(ctx.t("users.email") + " *", value=acc.email if acc else "").props("outlined dense") \
            .classes("w-full")
        role = ui.select({r: ctx.t(f"role.{r}") for r in ROLES}, value=acc.role if acc else "student",
                         label=ctx.t("users.role")).props("outlined dense").classes("w-full")
        teachers = _teacher_options(ctx)
        default_teacher = acc.teacher_id if acc and acc.teacher_id in teachers else (
            ctx.user.account_id if ctx.user.account_id in teachers else next(iter(teachers), None))
        teacher = ui.select(teachers, value=default_teacher, label=ctx.t("users.teacher")) \
            .props("outlined dense").classes("w-full")
        teacher.bind_visibility_from(role, "value", backward=lambda r: r == "student")
        if mine:
            role.set_visibility(False)
            teacher.set_visibility(False)
        active = ui.switch(ctx.t("users.active"), value=acc.active if acc else True)
        password = None
        if acc is None:
            password = ui.input(ctx.t("users.password_new"), password=True, password_toggle_button=True) \
                .props("outlined dense autocomplete=new-password").classes("w-full")
            ui.label(ctx.t("users.password_hint")).classes("text-xs text-grey-7")
        message = ui.label("").classes("text-negative text-sm")

        async def save() -> None:
            try:
                if acc is None:
                    from ..accounts import generate_password
                    pw = password.value or generate_password()
                    new_role = "student" if mine else role.value
                    new_teacher = ctx.user.account_id if mine else (teacher.value if new_role == "student" else None)
                    new = await run.io_bound(lambda: store.create(username.value or "", pw, role=new_role,
                                                                  full_name=full_name.value or "",
                                                                  email=email.value or "", must_change=True,
                                                                  teacher_id=new_teacher))
                    if not active.value:
                        await run.io_bound(lambda: store.update(new.id, active=False))
                    dialog.close()
                    if not password.value:
                        _show_passwords(ctx, [{"username": new.username, "full_name": new.full_name,
                                               "role": new.role, "password": pw, "status": "created"}])
                    else:
                        ui.notify(ctx.t("users.created", name=new.username), type="positive")
                elif mine:
                    await run.io_bound(lambda: store.update(acc.id, full_name=full_name.value or "",
                                                            email=email.value or "", active=active.value))
                    dialog.close()
                    ui.notify(ctx.t("users.saved", name=acc.username), type="positive")
                else:
                    await run.io_bound(lambda: store.update(
                        acc.id, full_name=full_name.value or "", email=email.value or "", role=role.value,
                        active=active.value, teacher_id=teacher.value if role.value == "student" else None))
                    dialog.close()
                    ui.notify(ctx.t("users.saved", name=acc.username), type="positive")
            except AccountError as e:
                message.text = _err(e, ctx.lang)
                return
            if on_done:
                on_done()

        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(ctx.t("common.cancel"), on_click=dialog.close).props("flat no-caps")
            ui.button(ctx.t("users.save"), icon="save", on_click=save).props("unelevated no-caps")
    dialog.open()


def _show_passwords(ctx, rows: list[dict]) -> None:
    """The generated passwords are shown only once: table + CSV download."""
    new = [r for r in rows if r.get("password")]
    with ui.dialog() as dialog, ui.card().classes("w-[40rem] max-w-full gap-2"):
        ui.label(ctx.t("users.passwords_title")).classes("text-lg font-medium")
        ui.label(ctx.t("users.passwords_info")).classes("text-sm text-warning")
        cols = [{"name": "username", "label": ctx.t("users.username"), "field": "username", "align": "left"},
                {"name": "full_name", "label": ctx.t("users.full_name"), "field": "full_name", "align": "left"},
                {"name": "password", "label": ctx.t("users.password"), "field": "password", "align": "left",
                 "classes": "font-mono"},
                {"name": "status", "label": ctx.t("users.status"), "field": "status", "align": "left"}]
        shown = [{**r, "status": ctx.t(f"users.import_{r['status']}") +
                  (f" ({ctx.t(r['error'])})" if r.get("error") and r["status"] == "error" else "")} for r in rows]
        ui.table(columns=cols, rows=shown, row_key="username").props("dense flat bordered") \
            .classes("w-full max-h-96")
        with ui.row().classes("w-full justify-end gap-2"):
            if new:
                ui.button(ctx.t("users.passwords_download"), icon="download",
                          on_click=lambda: ui.download.content(passwords_csv(new).encode("utf-8"),
                                                               "sql-trainer-accounts.csv", "text/csv")) \
                    .props("outline no-caps")
            ui.button(ctx.t("common.close"), on_click=dialog.close).props("unelevated no-caps")
    dialog.open()


def _import_dialog(ctx, on_done, *, mine: bool = False) -> None:
    """CSV import; mine: students of the current teacher (no role / teacher columns needed)."""
    store: AccountStore = ctx.state.accounts
    with ui.dialog() as dialog, ui.card().classes("w-[40rem] max-w-full gap-2"):
        ui.label(ctx.t("users.import_title")).classes("text-lg font-medium")
        ui.markdown(ctx.t("users.import_info")).classes("text-sm")
        text = ui.textarea(placeholder="username;full_name;email\njnovak;Jan Novák;jnovak@studenti.czu.cz") \
            .props("outlined").classes("w-full font-mono")

        async def on_upload(e) -> None:
            try:
                text.value = (await e.file.read()).decode("utf-8-sig")
            except UnicodeDecodeError:
                text.value = (await e.file.read()).decode("cp1250")

        ui.upload(label=ctx.t("users.import_file"), auto_upload=True, on_upload=on_upload) \
            .props("accept=.csv,.txt flat bordered dense").classes("w-full")
        with ui.row().classes("gap-2"):
            role = ui.select({r: ctx.t(f"role.{r}") for r in ROLES}, value="student",
                             label=ctx.t("users.import_role")).props("outlined dense").classes("w-60")
            teachers = _teacher_options(ctx)
            teacher = ui.select(teachers, value=ctx.user.account_id if ctx.user.account_id in teachers else None,
                                label=ctx.t("users.import_teacher")).props("outlined dense").classes("w-60")
        if mine:
            role.set_visibility(False)
            teacher.set_visibility(False)

        async def go() -> None:
            try:
                if mine:        # a teacher creates only their own students (role / teacher columns ignored)
                    rows = await run.io_bound(lambda: store.import_csv(text.value or "", "student",
                                                                       ctx.user.account_id, only_students=True))
                else:
                    rows = await run.io_bound(store.import_csv, text.value or "", role.value, teacher.value)
            except Exception as e:                       # e.g. a broken CSV
                notify_error(ctx, "E3001", "users.import_failed", error=str(e))
                return
            dialog.close()
            if not rows:
                ui.notify(ctx.t("users.import_empty"), type="warning")
                return
            _show_passwords(ctx, rows)
            on_done()

        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(ctx.t("common.cancel"), on_click=dialog.close).props("flat no-caps")
            ui.button(ctx.t("users.import_go"), icon="group_add", on_click=go).props("unelevated no-caps")
    dialog.open()


def _detail_dialog(ctx, acc, refresh, *, mine: bool = False) -> None:
    """Progress of one user and the actions: an administrator everything, a teacher (mine) for their own
    students edit, new password and block."""
    store: AccountStore = ctx.state.accounts
    data = store.progress(acc.id)
    with ui.dialog() as dialog, ui.card().classes("w-[44rem] max-w-full gap-2"):
        ui.label(f"{acc.display} ({acc.username})").classes("text-lg font-medium")
        ui.label(f"{ctx.t(f'role.{acc.role}')} · {ctx.t('users.active') if acc.active else ctx.t('users.inactive')}"
                 f" · {ctx.t('users.last_login')}: {acc.last_login or '–'}").classes("text-sm text-grey-8")
        rows = []
        seen: set[str] = set()
        for topic, _ in ctx.content.exercises():
            if topic.id in seen:
                continue
            seen.add(topic.id)
            exs = topic.exercises
            solved = sum(1 for ex in exs if data.get(ex.id, {}).get("solved"))
            tried = [ex for ex in exs if ex.id in data]
            if tried:
                rows.append({"topic": ctx.tr(topic.title), "solved": f"{solved} / {len(exs)}",
                             "updated": max((data[ex.id].get("updated", "") for ex in tried), default="")})
        if rows:
            cols = [{"name": "topic", "label": ctx.t("users.topic"), "field": "topic", "align": "left"},
                    {"name": "solved", "label": ctx.t("users.solved"), "field": "solved"},
                    {"name": "updated", "label": ctx.t("users.updated"), "field": "updated"}]
            ui.table(columns=cols, rows=rows, row_key="topic").props("dense flat bordered").classes("w-full max-h-96")
        else:
            ui.label(ctx.t("users.no_progress")).classes("text-grey-7")

        if ctx.user.is_admin or mine:
            def done() -> None:
                dialog.close()
                refresh()

            async def reset() -> None:
                pw = await run.io_bound(store.reset_password, acc.id)
                dialog.close()
                _show_passwords(ctx, [{"username": acc.username, "full_name": acc.full_name, "role": acc.role,
                                       "password": pw, "status": "reset"}])

            async def delete() -> None:
                try:
                    await run.io_bound(store.delete, acc.id)
                except AccountError as e:
                    ui.notify(_err(e, ctx.lang), type="negative")
                    return
                await run.io_bound(ctx.engine.drop_sandbox, f"u{acc.id}")
                ui.notify(ctx.t("users.deleted", name=acc.username), type="positive")
                done()

            with ui.row().classes("w-full gap-2 pt-2"):
                ui.button(ctx.t("users.edit"), icon="edit",
                          on_click=lambda: (dialog.close(), _user_dialog(ctx, acc, refresh, mine=mine))) \
                    .props("outline no-caps")
                ui.button(ctx.t("users.reset_password"), icon="key",
                          on_click=lambda: confirm(ctx, ctx.t("users.reset_confirm", name=acc.username), reset,
                                                   danger=False)).props("outline no-caps")
                ui.space()
                if acc.id != ctx.user.account_id and not mine:
                    ui.button(ctx.t("users.delete"), icon="delete",
                              on_click=lambda: confirm(ctx, ctx.t("users.delete_confirm", name=acc.username),
                                                       delete)).props("outline color=negative no-caps")
        with ui.row().classes("w-full justify-end"):
            ui.button(ctx.t("common.close"), on_click=dialog.close).props("flat no-caps")
    dialog.open()


def users_csv(ctx, accounts, total: int, teachers: dict[int, str] | None = None) -> str:
    teachers = teachers or {}
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["username", "full_name", "email", "role", "teacher", "active", "solved", "total", "last_login",
                "created"])
    for a in accounts:
        w.writerow([a.username, a.full_name, a.email, a.role, teachers.get(a.teacher_id, ""), int(a.active),
                    a.solved, total, a.last_login or "", a.created])
    return "﻿" + buf.getvalue()


async def users_page(state: AppState, *, mine: bool = False) -> None:
    """mine: /students - the current teacher's students; else /users - all accounts (administrator)."""
    key = "students" if mine else "users"
    name = i18n.t(f"{key}.title", _lang(state))
    with frame(state, active=key, crumbs=[name], title=name) as ctx:
        store: AccountStore = state.accounts
        total = len(ctx.content.exercises())
        ui.html(f"<h1>{ctx.t(f'{key}.title')}</h1>", sanitize=False)
        ui.label(ctx.t("students.info" if mine else "users.info_admin")).classes("text-sm text-grey-8")
        accounts: dict[int, object] = {}
        teacher_names: dict[int, str] = {}

        with ui.row().classes("w-full items-center gap-2"):
            search = ui.input(placeholder=ctx.t("users.filter")).props("dense outlined clearable") \
                .classes("w-64")
            role_filter = ui.select({"": ctx.t("users.all_roles")} | {r: ctx.t(f"role.{r}") for r in ROLES},
                                    value="").props("dense outlined").classes("w-40")
            role_filter.set_visibility(not mine)
            ui.space()
            ui.button(ctx.t("students.add" if mine else "users.add"), icon="person_add",
                      on_click=lambda: _user_dialog(ctx, None, refresh, mine=mine)).props("unelevated no-caps")
            ui.button(ctx.t("users.import"), icon="group_add",
                      on_click=lambda: _import_dialog(ctx, refresh, mine=mine)).props("outline no-caps")
            ui.button(ctx.t("users.export"), icon="download",
                      on_click=lambda: ui.download.content(
                          users_csv(ctx, list(accounts.values()), total, teacher_names).encode("utf-8"),
                          f"sql-trainer-{key}.csv", "text/csv")).props("outline no-caps")

        cols = [{"name": "username", "label": ctx.t("users.username"), "field": "username", "sortable": True,
                 "align": "left"},
                {"name": "full_name", "label": ctx.t("users.full_name"), "field": "full_name", "sortable": True,
                 "align": "left"},
                {"name": "email", "label": ctx.t("users.email"), "field": "email", "align": "left"},
                {"name": "role", "label": ctx.t("users.role"), "field": "role_text", "sortable": True,
                 "align": "left"},
                {"name": "teacher", "label": ctx.t("users.teacher"), "field": "teacher", "sortable": True,
                 "align": "left"},
                {"name": "solved", "label": ctx.t("users.solved"), "field": "solved", "sortable": True},
                {"name": "last_login", "label": ctx.t("users.last_login"), "field": "last_login", "sortable": True},
                {"name": "state", "label": ctx.t("users.status"), "field": "state", "align": "left"}]
        table = ui.table(columns=cols, rows=[], row_key="id", pagination={"rowsPerPage": 50, "sortBy": "username"}) \
            .props("dense flat bordered").classes("w-full users-table cursor-pointer")
        count = ui.label("").classes("text-xs text-grey-7")

        if mine:
            cols = [c for c in cols if c["name"] not in ("role", "teacher")]
        table.columns = cols

        def refresh() -> None:
            accounts.clear()
            teacher_names.clear()
            teacher_names.update({t.id: t.username for t in store.teachers()})
            for a in store.list_accounts(teacher_id=ctx.user.account_id if mine else None):
                accounts[a.id] = a
            q = (search.value or "").strip().lower()
            rows = []
            for a in accounts.values():
                if role_filter.value and a.role != role_filter.value:
                    continue
                if q and q not in f"{a.username} {a.full_name} {a.email}".lower():
                    continue
                rows.append({"id": a.id, "username": a.username, "full_name": a.full_name, "email": a.email,
                             "role_text": ctx.t(f"role.{a.role}"), "solved": a.solved,
                             "teacher": teacher_names.get(a.teacher_id, "") if a.role == "student" else "",
                             "last_login": a.last_login or "",
                             "state": ctx.t("users.active") if a.active else ctx.t("users.inactive")})
            table.rows = rows
            table.update()
            count.text = ctx.t("users.count", shown=len(rows), total=len(accounts), exercises=total)

        def on_row(e) -> None:
            row = e.args[1] if isinstance(e.args, list) and len(e.args) > 1 else {}
            acc = store.get(int(row.get("id", 0) or 0))
            if acc and (not mine or acc.teacher_id == ctx.user.account_id):
                _detail_dialog(ctx, acc, refresh, mine=mine)

        table.on("rowClick", on_row)
        search.on_value_change(lambda e: refresh())
        role_filter.on_value_change(lambda e: refresh())
        refresh()


def login_redirect(path: str) -> str:
    return f"/login?next={quote(path, safe='/?=&')}"
