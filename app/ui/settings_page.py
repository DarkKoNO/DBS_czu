"""Settings: language, display, database, data reset, progress, about."""
from __future__ import annotations

from pathlib import Path
from typing import Awaitable, Callable

from nicegui import app, background_tasks, run, ui

from .. import __version__, copies, i18n, tables
from ..db.engine import SQLError
from ..state import AppState, build_engine
from . import mydb
from ..errors import error_message, notify_error
from .layout import fav_star_html, frame


def confirm(ctx, text: str, action: Callable[[], Awaitable[None] | None], danger: bool = True) -> None:
    with ui.dialog() as dialog, ui.card():
        ui.label(text).classes("text-base max-w-md")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(ctx.t("common.cancel"), on_click=dialog.close).props("flat")

            async def ok() -> None:
                dialog.close()
                res = action()
                if res is not None:
                    await res

            ui.button(ctx.t("common.confirm"), on_click=ok).props("color=negative" if danger else "color=primary")
    dialog.open()


def section(title: str):
    card = ui.card().classes("w-full").props("flat bordered")
    with card:
        ui.label(title).classes("text-lg font-bold text-primary")
    return card


async def settings_page(state: AppState) -> None:
    with frame(state, active="settings", title_key="settings.title") as ctx:
        cfg = state.config
        ui.html(f"<h1>{ctx.t('settings.title')}{fav_star_html(ctx, 'settings')}</h1>", sanitize=False)

        if ctx.multi_user:  # account: who is logged in, links to the account page and the user list
            with section(ctx.t("account.title")):
                ui.label(f"{ctx.user.name} · {ctx.t(f'role.{ctx.user.role}')}")
                with ui.row().classes("gap-2"):
                    ui.button(ctx.t("account.password"), icon="key", on_click=lambda: ui.navigate.to("/account")) \
                        .props("outline no-caps")
                    if ctx.user.is_teacher:
                        ui.button(ctx.t("nav.students"), icon="school",
                                  on_click=lambda: ui.navigate.to("/students")).props("outline no-caps")
                    if ctx.user.is_admin:
                        ui.button(ctx.t("nav.users"), icon="group", on_click=lambda: ui.navigate.to("/users")) \
                            .props("outline no-caps")
                    ui.button(ctx.t("nav.logout"), icon="logout", on_click=lambda: ui.navigate.to("/logout")) \
                        .props("outline no-caps")

        # 1. language
        with section(ctx.t("settings.language")):
            def set_lang(e) -> None:
                app.storage.user["lang"] = e.value
                ui.navigate.reload()
            ui.select({lang: i18n.language_name(lang) for lang in i18n.languages()}, value=ctx.lang,
                      on_change=set_lang).props("outlined dense").classes("w-60")

        # 2. display
        with section(ctx.t("settings.display")):
            def set_scale(e) -> None:
                app.storage.user["font_scale"] = e.value
                ui.run_javascript(f"window.sqlTrainerScale({float(e.value)})")
            ui.toggle({1.0: ctx.t("settings.font_normal"), 1.3: ctx.t("settings.font_large"),
                       1.6: ctx.t("settings.font_huge")},
                      value=min((1.0, 1.3, 1.6), key=lambda v: abs(v - ctx.font_scale)), on_change=set_scale)
            ui.label(ctx.t("settings.font_info")).classes("text-xs text-grey-7")

            def set_dark(e) -> None:
                app.storage.user["dark"] = e.value
                ui.navigate.reload()
            ui.switch(ctx.t("settings.dark"), value=ctx.dark, on_change=set_dark)

        # 3. database
        with section(ctx.t("settings.database")):
            if not ctx.can_admin:
                ui.label(ctx.t("settings.admin_only")).classes("text-grey-7")
            else:
                _database_section(ctx, state)
                ui.separator()
                ui.label(ctx.t("erd_editor.settings_info")).classes("text-sm text-grey-8")
                ui.button(ctx.t("erd_editor.title"), icon="schema",
                          on_click=lambda: ui.navigate.to("/erd-editor")).props("outline no-caps")

        # one user / more users with login (admin only)
        if ctx.can_admin:
            from .users_section import users_section
            with section(ctx.t("users_mode.title")):
                users_section(ctx, state)

        # contact of the administrator, shown in error messages (admin only)
        if ctx.can_admin:
            with section(ctx.t("settings.support_title")):
                ui.label(ctx.t("settings.support_info")).classes("text-sm text-grey-8")
                with ui.row().classes("items-center gap-2"):
                    email_in = ui.input(ctx.t("settings.support_email"), value=ctx.support_email)
                    email_in.props("outlined dense type=email").classes("w-80")

                    def save_support() -> None:
                        value = (email_in.value or "").strip()
                        try:
                            state.site.set("support_email", value)
                        except OSError as e:
                            notify_error(ctx, "E2006", "settings.support_failed", error=str(e))
                            return
                        ui.notify(ctx.t("settings.support_saved"), type="positive")
                    ui.button(ctx.t("users.save"), icon="save", on_click=save_support).props("unelevated no-caps")
                example = error_message(ctx.t, "E0000", ctx.t("mydb.failed", error="…"), ctx.support_email)
                ui.label(ctx.t("settings.support_example", example=example)) \
                    .classes("text-xs text-grey-7 whitespace-pre-line")

        # 4. my database (the teaching database is read-only and needs no reset)
        with section(ctx.t("mydb.title")):
            ui.label(ctx.t("mydb.info")).classes("text-sm text-grey-8")
            content_label = ui.label("").classes("text-sm")

            async def show_content() -> None:
                infos = await run.io_bound(ctx.engine.tables, ctx.my_db)
                content_label.text = ctx.t("mydb.contains", content=mydb.summary(ctx, infos))

            await show_content()
            ui.button(ctx.t("mydb.reload"), icon="restart_alt",
                      on_click=lambda: mydb.reload_dialog(ctx, lambda: background_tasks.create(show_content())).open())                 .props("outline color=negative no-caps")

        # 4b. example copies: the user's own, and the cleanup (administrator)
        with section(ctx.t("copies.title")):
            await _copies_section(ctx, state)

        # 5. progress
        with section(ctx.t("settings.progress")):
            solved = len(ctx.progress.solved_ids())
            total = len(ctx.content.exercises())
            ui.label(ctx.t("settings.progress_info", solved=solved, total=total))
            if ctx.user.account_id is None:
                ui.label(ctx.t("settings.progress_file", path=str(cfg.data_dir / "progress.json"))) \
                    .classes("text-xs text-grey-7")
            with ui.row().classes("gap-2 items-center"):
                ui.button(ctx.t("settings.progress_export"), icon="download",
                          on_click=lambda: ui.download.content(ctx.progress.export_json(), "sql-trainer-progress.json",
                                                               "application/json")).props("outline no-caps")

                async def on_upload(e) -> None:
                    try:
                        n = ctx.progress.import_json(await e.file.text())
                        ui.notify(ctx.t("settings.progress_imported", n=n), type="positive")
                    except (ValueError, UnicodeDecodeError) as ex:
                        notify_error(ctx, "E2005", "settings.progress_import_failed", error=str(ex))

                if not ctx.multi_user:     # more users: the teacher sees the progress, so it is not imported
                    ui.upload(label=ctx.t("settings.progress_import"), auto_upload=True, on_upload=on_upload) \
                        .props("accept=.json flat bordered dense").classes("w-72")
                ui.button(ctx.t("settings.progress_clear"), icon="delete",
                          on_click=lambda: confirm(ctx, ctx.t("settings.progress_clear_confirm"),
                                                   lambda: (ctx.progress.clear(),
                                                            ui.notify(ctx.t("settings.progress_cleared")))[-1] and None)) \
                    .props("outline color=negative no-caps")

        # 6. about
        with section(ctx.t("settings.about")):
            rows = [(ctx.t("about.version"), __version__),
                    (ctx.t("about.mode"), cfg.mode),
                    (ctx.t("about.engine"), ctx.engine.describe()),
                    (ctx.t("about.sandbox"), ctx.my_db.location),
                    (ctx.t("about.content"), ctx.t("about.content_errors", n=len(ctx.content.errors)))]
            for k, v in rows:
                with ui.row().classes("gap-2"):
                    ui.label(k + ":").classes("font-medium w-40")
                    ui.label(str(v)).classes("font-mono text-sm")
            for e in ctx.content.errors:
                ui.label("• " + e).classes("text-negative text-sm font-mono")


async def _copies_section(ctx, state: AppState) -> None:
    ui.label(ctx.t("copies.info")).classes("text-sm text-grey-8")
    mine = ui.label("").classes("text-sm")

    async def show_mine() -> None:
        try:
            stats = await run.io_bound(ctx.engine.copy_stats, ctx.user.id)
            mine.text = ctx.t("copies.mine", n=stats.count, size=copies.format_size(stats.bytes))
        except Exception as e:          # statistics only; the buttons still work
            mine.text = ctx.t("copies.stats_failed", error=str(e))

    await show_mine()

    async def drop_mine() -> None:
        try:
            stats = await run.io_bound(ctx.engine.drop_copies, ctx.user.id)
        except Exception as e:
            notify_error(ctx, "E6004", "copies.drop_failed", error=str(e))
            return
        ctx.active_copy = None
        ui.notify(ctx.t("copies.dropped", n=stats.count, size=copies.format_size(stats.bytes)), type="positive")
        await show_mine()

    ui.button(ctx.t("copies.drop_mine"), icon="delete",
              on_click=lambda: confirm(ctx, ctx.t("copies.drop_mine_confirm"), drop_mine)) \
        .props("outline color=negative no-caps")

    if not ctx.can_admin:
        return
    ui.separator()
    ui.label(ctx.t("copies.admin_title")).classes("font-medium")
    total = ui.label("").classes("text-sm")
    last = ui.label("").classes("text-sm whitespace-pre-line")

    async def show_admin() -> None:
        try:
            stats = await run.io_bound(ctx.engine.copy_stats)
            total.text = ctx.t("copies.total", n=stats.count, size=copies.format_size(stats.bytes))
        except Exception as e:
            total.text = ctx.t("copies.stats_failed", error=str(e))
        info = copies.last_cleanup(state)
        if info is None:
            last.text = ctx.t("copies.last_never")
        else:
            last.text = ctx.t("copies.last", at=str(info.get("at", "")).replace("T", " "),
                              n=info.get("count", 0), size=copies.format_size(int(info.get("bytes", 0))))
            if info.get("error"):
                last.text += "\n" + ctx.t("copies.last_error", error=info["error"])

    await show_admin()
    with ui.row().classes("items-center gap-2"):
        days = ui.number(ctx.t("copies.days"), value=copies.max_age_days(state), min=0, max=3650, step=1,
                         format="%g").props("outlined dense").classes("w-72")

        def save_days() -> None:
            try:
                state.site.set(copies.KEY_DAYS, max(0.0, float(days.value or 0)))
            except (OSError, ValueError) as e:
                notify_error(ctx, "E6007", "copies.days_failed", error=str(e))
                return
            ui.notify(ctx.t("copies.days_saved"), type="positive")

        ui.button(ctx.t("users.save"), icon="save", on_click=save_days).props("unelevated no-caps")
    ui.label(ctx.t("copies.days_info")).classes("text-xs text-grey-7")

    async def clean_now() -> None:
        try:
            stats = await run.io_bound(copies.cleanup, state)
        except Exception as e:
            notify_error(ctx, "E6005", "copies.cleanup_failed", error=str(e))
            return
        ui.notify(ctx.t("copies.cleaned", n=stats.count, size=copies.format_size(stats.bytes)), type="positive")
        await show_admin()
        await show_mine()

    ui.button(ctx.t("copies.clean_now"), icon="cleaning_services", on_click=clean_now).props("outline no-caps")


def _database_section(ctx, state: AppState) -> None:
    cfg = state.config
    db = cfg.database
    ui.label(ctx.t("settings.db_current", engine=ctx.engine.describe())).classes("text-sm")
    options = {"bundled": ctx.t("settings.db_bundled"), "sqlite": ctx.t("settings.db_sqlite"),
               "postgres": ctx.t("settings.db_postgres")}
    if cfg.in_docker:           # Docker: PostgreSQL only (approved), no SQLite
        options.pop("sqlite")
    choice = ui.radio(options,
                      value=db["engine"] if db["engine"] in ("bundled", "sqlite", "postgres") else ctx.engine.name
                      ).props("inline")

    bundled_box = ui.column().classes("w-full gap-2")
    sqlite_box = ui.column().classes("w-full gap-2")
    pg_box = ui.column().classes("w-full gap-2")
    boxes = {"bundled": bundled_box, "sqlite": sqlite_box, "postgres": pg_box}
    choice.on_value_change(lambda e: [box.set_visibility(e.value == key) for key, box in boxes.items()])

    with bundled_box:
        _bundled_section(ctx, state)

    with sqlite_box:
        path_in = ui.input(ctx.t("settings.sqlite_path"), value=db["sqlite_path"]).props("outlined dense").classes("w-96")

        async def use_sqlite(create: bool) -> None:
            db["sqlite_path"] = path_in.value.strip() or "data/cinema.db"
            db["engine"] = "sqlite"
            path = cfg.resolve(db["sqlite_path"])
            try:
                if create:
                    from ..db.sqlite_engine import create_database
                    await run.io_bound(create_database, path)
                engine = await run.io_bound(build_engine, cfg)
            except Exception as e:
                notify_error(ctx, "E2001", "settings.db_failed", error=str(e))
                return
            await run.io_bound(state.stop_bundled)
            state.switch_engine(engine)
            cfg.save()
            ui.notify(ctx.t("settings.db_switched", engine=engine.describe()), type="positive")
            ui.navigate.reload()

        with ui.row().classes("gap-2"):
            ui.button(ctx.t("settings.sqlite_use"), icon="check", on_click=lambda: use_sqlite(False)).props("no-caps")
            ui.button(ctx.t("settings.sqlite_create"), icon="add_circle",
                      on_click=lambda: confirm(ctx, ctx.t("settings.sqlite_create_confirm", path=path_in.value),
                                               lambda: use_sqlite(True))).props("outline no-caps")
        ui.label(ctx.t("settings.sqlite_info")).classes("text-xs text-grey-7")

    with pg_box:
        with ui.grid(columns=3).classes("gap-2"):
            host = ui.input(ctx.t("settings.pg_host"), value=db["pg_host"]).props("outlined dense")
            port = ui.number(ctx.t("settings.pg_port"), value=db["pg_port"], format="%d").props("outlined dense")
            dbname = ui.input(ctx.t("settings.pg_database"), value=db["pg_database"]).props("outlined dense")
            user = ui.input(ctx.t("settings.pg_user"), value=db["pg_user"]).props("outlined dense")
            password = ui.input(ctx.t("settings.pg_password"), value=cfg.pg_password, password=True,
                                password_toggle_button=True).props("outlined dense")
            schema = ui.input(ctx.t("settings.pg_schema"), value=db["pg_schema"]).props("outlined dense")
        ui.label(ctx.t("settings.pg_password_info")).classes("text-xs text-grey-7")
        status = ui.label().classes("text-sm")

        def make_engine():
            from ..db.postgres_engine import PostgresEngine
            return PostgresEngine(host=host.value, port=int(port.value or 5432), database=dbname.value,
                                  user=user.value, password=password.value, schema=(schema.value or "sql_trainer"),
                                  timeout_s=cfg.limits["query_timeout_s"], max_rows=cfg.limits["max_rows"])

        def store_values() -> None:
            db.update(pg_host=host.value, pg_port=int(port.value or 5432), pg_database=dbname.value,
                      pg_user=user.value, pg_schema=schema.value or "sql_trainer")

        async def test() -> None:
            try:
                version = await run.io_bound(lambda: make_engine().test_connection())
                status.text = "✓ " + ctx.t("settings.pg_ok", version=version.split(",")[0])
                status.classes(replace="text-sm text-positive")
            except (SQLError, ValueError, RuntimeError) as e:
                status.text = error_message(ctx.t, "E2002", ctx.t("settings.pg_fail", error=getattr(e, "message", str(e))),
                                            ctx.support_email)
                status.classes(replace="text-sm text-negative whitespace-pre-line")

        async def initialize() -> None:
            try:
                engine = make_engine()
                exists = await run.io_bound(engine.schema_exists)
            except Exception as e:
                notify_error(ctx, "E2003", "settings.pg_fail", error=str(e))
                return

            async def go() -> None:
                try:
                    await run.io_bound(engine.initialize)
                except Exception as e:
                    notify_error(ctx, "E2007", "settings.pg_fail", error=str(e))
                    return
                ui.notify(ctx.t("settings.pg_initialized", schema=engine.schema), type="positive")

            if exists:
                confirm(ctx, ctx.t("settings.pg_init_confirm", schema=engine.schema), go)
            else:
                await go()

        async def use_pg() -> None:
            try:
                engine = make_engine()
                if not await run.io_bound(engine.is_initialized):
                    ui.notify(ctx.t("settings.pg_not_initialized"), type="warning")
                    return
            except Exception as e:
                notify_error(ctx, "E2004", "settings.pg_fail", error=str(e))
                return
            store_values()
            db["engine"] = "postgres"
            cfg.save_password(password.value)
            cfg.save()
            await run.io_bound(state.stop_bundled)
            state.switch_engine(engine)
            tables.clear_cache()
            ui.notify(ctx.t("settings.db_switched", engine=engine.describe()), type="positive")
            ui.navigate.reload()

        with ui.row().classes("gap-2"):
            ui.button(ctx.t("settings.pg_test"), icon="lan", on_click=test).props("outline no-caps")
            ui.button(ctx.t("settings.pg_init"), icon="database", on_click=initialize).props("outline no-caps")
            ui.button(ctx.t("settings.pg_use"), icon="check", on_click=use_pg).props("no-caps")

    for key, box in boxes.items():
        box.set_visibility(choice.value == key)


def _bundled_section(ctx, state: AppState) -> None:
    """Bundled PostgreSQL: its state (running / SQLite fallback and why), Use / Try again."""
    from ..db.bundled import BundledError
    from ..state import make_bundled
    from .layout import bundled_error_text
    cfg = state.config
    db = cfg.database
    server = state.bundled
    active = db["engine"] == "bundled" and ctx.engine.name == "postgres" and server is not None and server.info
    if active:
        info = server.info
        ui.label("✓ " + ctx.t("settings.bundled_running", version=info.version, port=info.port)
                 ).classes("text-sm text-positive")
        size_label = ui.label().classes("text-xs text-grey-7")

        async def show_size() -> None:
            size = await run.io_bound(server.size)
            size_label.text = ctx.t("settings.bundled_data", path=str(server.data_dir),
                                    size=copies.format_size(size))
        ui.timer(0.1, show_size, once=True)
    elif server is not None and server.error is not None:
        ui.label(error_message(ctx.t, server.error.code, ctx.t("bundled.fallback",
                                                               reason=bundled_error_text(ctx, server.error)),
                               ctx.support_email)).classes("text-sm text-negative whitespace-pre-line")
    if server is not None and server.warning is not None:
        ui.label(error_message(ctx.t, server.warning.code, ctx.t("bundled.upgrade_failed", new=server.major,
                                                                 reason=bundled_error_text(ctx, server.warning)),
                               ctx.support_email)).classes("text-sm text-warning whitespace-pre-line")
    ui.label(ctx.t("settings.bundled_info")).classes("text-xs text-grey-7")
    if active:
        return
    busy = ui.label(ctx.t("settings.bundled_starting")).classes("text-sm")
    busy.set_visibility(False)

    async def use_bundled() -> None:
        busy.set_visibility(True)
        button.disable()
        old = db["engine"]
        db["engine"] = "bundled"
        new_server = state.bundled or make_bundled(cfg)
        try:
            engine = await run.io_bound(build_engine, cfg, new_server)
        except Exception as e:
            db["engine"] = old
            state.bundled = new_server
            busy.set_visibility(False)
            button.enable()
            reason = bundled_error_text(ctx, e) if isinstance(e, BundledError) else str(e)
            notify_error(ctx, "E7012", "settings.bundled_failed", reason=reason)
            return
        state.bundled = new_server
        state.switch_engine(engine)
        cfg.save()
        ui.notify(ctx.t("settings.db_switched", engine=engine.describe()), type="positive")
        ui.navigate.reload()

    retry = db["engine"] == "bundled"
    button = ui.button(ctx.t("settings.bundled_retry" if retry else "settings.bundled_use"),
                       icon="refresh" if retry else "check", on_click=use_bundled).props("no-caps")
