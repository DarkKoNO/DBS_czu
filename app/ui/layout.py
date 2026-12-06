"""Page frame: top bar, left menu, right content column, floating table windows."""
from __future__ import annotations

import html
import unicodedata
from contextlib import contextmanager
from typing import Iterator
from urllib.parse import quote

from nicegui import app, ui

from .. import i18n
from ..errors import notify_error
from ..state import AppState
from .context import PageContext
from .table_window import TableWindows

APP_TITLE = "Database systems PEF CZU"     # the localized name is the i18n key app.title
SESSION_CHECK_S = 30                       # web mode: how often an open page checks the login is still valid


def _topic_done(ctx: PageContext, topic) -> bool:
    if topic is None or not topic.exercises:
        return False
    solved = ctx.progress.solved_ids()
    return all(ex.id in solved for ex in topic.exercises)


def _norm(text: str) -> str:
    """Text for the menu filter: lower case without diacritics (the same as stNorm in JavaScript)."""
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))


def _all_langs(text) -> str:
    if isinstance(text, dict):
        return " ".join(str(v) for v in text.values() if v)
    return str(text or "")


def _star(ctx: PageContext, item_id: str, cls: str) -> str:
    """Favorite star (☆ / ★); a click toggles it everywhere on the page (stFav in theme.JS)."""
    on = item_id in ctx.favorites
    tip = ctx.t("fav.remove" if on else "fav.add")
    return (f'<span class="{cls}{" on" if on else ""}" data-fav="{html.escape(item_id, quote=True)}" role="button" '
            f'title="{html.escape(tip, quote=True)}" onclick="stFav(event, this.dataset.fav)">{"★" if on else "☆"}</span>')


def fav_star_html(ctx: PageContext, item_id: str | None) -> str:
    """The star after the main heading of a page (empty for pages that are not in the menu)."""
    if not item_id or ctx.content.item(item_id) is None:
        return ""
    return _star(ctx, item_id, "h1-fav")


def _menu_item_html(ctx: PageContext, it, active: str | None, show_checks: bool, extra: str = "",
                    copy: bool = False) -> str:
    classes = "menu-item" + (" fav-copy" if copy else "")
    if it.id == active and not copy:
        classes += " active"
    if it.status == "coming":
        classes += " coming"
    label = html.escape(ctx.tr(it.title))
    tail = ""
    if it.status == "coming":
        tail = f'<span class="coming-badge">{html.escape(ctx.t("menu.coming"))}</span>'
    elif it.status == "error":
        tail = '<span class="menu-error">!</span>'
    elif show_checks and _topic_done(ctx, it.topic):
        tail = '<span class="menu-check">✓</span>'
    search = html.escape(_norm(_all_langs(it.title) + " " + it.id + " " + extra), quote=True)
    return (f'<a class="{classes}" href="{html.escape(it.url, quote=True)}" data-s="{search}" '
            f'data-id="{html.escape(it.id, quote=True)}">'
            f'<span class="mi-label">{label}</span>{tail}{_star(ctx, it.id, "mi-fav")}</a>')


def _favorites_html(ctx: PageContext, active: str | None) -> str:
    """Favorites on top of the menu (copies of the menu items, in the order they were added)."""
    items = []
    for fid in ctx.favorites:
        found = ctx.content.item(fid)
        if found:
            items.append(_menu_item_html(ctx, found[1], active, True, "", copy=True))
    return (f'<div class="mnav-fav" data-add="{html.escape(ctx.t("fav.add"), quote=True)}" '
            f'data-remove="{html.escape(ctx.t("fav.remove"), quote=True)}">'
            f'<div class="mnav-fav-title"><span class="fav-star">★</span> {html.escape(ctx.t("fav.title"))}</div>'
            f'<div class="mnav-fav-list">{"".join(items)}</div>'
            f'<div class="mnav-fav-empty"{" hidden" if items else ""}>{html.escape(ctx.t("fav.empty"))}</div></div>')


def _menu(ctx: PageContext, active: str | None) -> None:
    """Menu: sections > groups > pages, with a filter box. Plain HTML (<details>), so that filtering and
    opening / closing run in the browser without a round trip; the open state is kept in localStorage."""
    show_checks = True              # local: data/progress.json, web: progress of the account
    parts = [f'<input class="mnav-filter" type="search" placeholder="{html.escape(ctx.t("menu.filter"), quote=True)}" '
             f'oninput="stMenuFilter(this)" onkeydown="stMenuKey(event, this)" aria-label="{html.escape(ctx.t("menu.filter"))}">',
             f'<div class="mnav-none" hidden>{html.escape(ctx.t("menu.no_match"))}</div>',
             _favorites_html(ctx, active), '<div class="mnav-tree">']
    for section in ctx.content.sections:
        sec_active = any(it.id == active for g in section.groups for it in g.items)
        sec_text = _norm(_all_langs(section.title))
        inner = []
        for group in section.groups:
            grp_active = any(it.id == active for it in group.items)
            grp_text = sec_text + " " + _norm(_all_langs(group.title))
            if len(group.items) == 1:
                inner.append(_menu_item_html(ctx, group.items[0], active, show_checks, grp_text))
                continue
            items = "".join(_menu_item_html(ctx, it, active, show_checks, grp_text) for it in group.items)
            done = sum(1 for it in group.items if it.status in ("ready", "page"))   # finished pages
            count = f'<span class="mnav-count">{done}/{len(group.items)}</span>' if done < len(group.items) else ""
            inner.append(f'<details class="mnav-grp" data-key="g:{html.escape(group.id)}"{" open" if grp_active else ""}>'
                         f'<summary>{html.escape(ctx.tr(group.title))}{count}</summary>{items}</details>')
        if not section.title or not section.id:
            parts.append("".join(inner))
            continue
        parts.append(f'<details class="mnav-sec" data-key="s:{html.escape(section.id)}"{" open" if sec_active else ""}>'
                     f'<summary>{html.escape(ctx.tr(section.title))}</summary>{"".join(inner)}</details>')
    parts.append("</div>")
    ui.html(f'<nav class="mnav">{"".join(parts)}</nav>', sanitize=False).classes("w-full")
    ui.timer(0.05, lambda: ui.run_javascript("stMenuRestore()"), once=True)


def _user_menu(ctx: PageContext) -> None:
    """Web mode: the logged-in user with links to the account, the user list and logout."""
    with ui.button(icon="account_circle").props("flat dense no-caps color=white").classes("user-btn") as btn:
        ui.label(ctx.user.name).classes("gt-md ml-1 text-sm ellipsis max-w-[10rem]")
        with ui.menu():
            ui.label(f"{ctx.user.name} · {ctx.t(f'role.{ctx.user.role}')}").classes("px-4 py-2 text-grey-8 text-sm")
            ui.separator()
            ui.menu_item(ctx.t("nav.account"), on_click=lambda: ui.navigate.to("/account"))
            if ctx.user.is_teacher:
                ui.menu_item(ctx.t("nav.students"), on_click=lambda: ui.navigate.to("/students"))
            if ctx.user.is_admin:
                ui.menu_item(ctx.t("nav.users"), on_click=lambda: ui.navigate.to("/users"))
            ui.menu_item(ctx.t("nav.logout"), on_click=lambda: ui.navigate.to("/logout"))
    btn.tooltip(ctx.t("nav.account"))


def _fav_args(args) -> tuple[str, bool]:
    a = args[0] if isinstance(args, list) and args else args
    if not isinstance(a, dict):
        return "", False
    return str(a.get("id") or ""), bool(a.get("on"))


def bundled_error_text(ctx: PageContext, err) -> str:
    """The reason of a BundledError in the user's language (+ the technical detail, in English)."""
    reason = ctx.t(err.key)
    return f"{reason} ({err.detail})" if err.detail else reason


def _bundled_notices(ctx: PageContext, state: AppState) -> None:
    """Bundled PostgreSQL: fallback to SQLite, a failed / done move to a new version – once per start and browser."""
    server = state.bundled
    start_id = state.extra.get("start_id")
    if server is None or not start_id or ctx.storage.get("db_notice") == start_id:
        return
    ctx.storage["db_notice"] = start_id
    if server.error is not None and state.engine.name == "sqlite":
        notify_error(ctx, server.error.code, "bundled.fallback", warning=True,
                     reason=bundled_error_text(ctx, server.error))
    if server.warning is not None:
        notify_error(ctx, server.warning.code, "bundled.upgrade_failed", warning=True,
                     new=server.major, reason=bundled_error_text(ctx, server.warning))
    if server.notice is not None:
        old, new = server.notice
        ui.notify(ctx.t("bundled.upgraded", old=old, new=new), type="positive", multi_line=True, timeout=0,
                  close_button=ctx.t("common.close"))


@contextmanager
def frame(state: AppState, active: str | None = None, crumbs: list[str] | None = None,
          title: str | None = None, title_key: str | None = None) -> Iterator[PageContext]:
    """title_key: an i18n key used as the page title and the breadcrumb (pages outside the menu content)."""
    ctx = PageContext(state)
    if title_key:
        title = ctx.t(title_key)
        crumbs = [title]
    app_title = ctx.t("app.title")
    ui.page_title(f"{title} – {app_title}" if title else app_title)
    ui.dark_mode(ctx.dark)
    ui.add_head_html(f"<style>:root {{ --font-scale: {ctx.font_scale}; }}</style>")
    ui.colors(primary="#1F4E79", secondary="#2E75B6", accent="#C55A11")

    with ui.header(elevated=True).classes("items-center gap-3 px-3 py-1 bg-primary no-wrap"):
        ui.button(icon="menu", on_click=lambda: drawer.toggle()).props("flat round dense color=white")
        ui.link(app_title, "/").classes("text-white text-lg font-bold no-underline whitespace-nowrap")
        if crumbs:
            ui.label(" › ".join(crumbs)).classes("text-white opacity-80 text-sm gt-xs ellipsis")
        ctx.header_slot = ui.row().classes("items-center gap-2")   # page-specific buttons
        ui.space()
        search = ui.input(placeholder=ctx.t("search.placeholder")).props(
            # standout's focused background must stay dark: the default (white) hid the white text
            'dense dark standout="bg-secondary text-white" clearable input-class=text-white').classes("w-48 gt-xs")
        search.on("keydown.enter", lambda: ui.navigate.to(f"/search?q={quote(search.value or '')}"))
        langs = {lang: lang.upper() for lang in i18n.languages()}

        def set_lang(e) -> None:
            if e.value and e.value != ctx.lang:
                app.storage.user["lang"] = e.value
                ui.navigate.reload()

        ui.toggle(langs, value=ctx.lang, on_change=set_lang).props(
            "dense flat toggle-color=white text-color=grey-4 color=transparent size=sm")
        ui.button(ctx.t("nav.playground"), icon="terminal", on_click=lambda: ui.navigate.to("/playground")) \
            .props("flat dense color=white no-caps")
        ui.button(icon="settings", on_click=lambda: ui.navigate.to("/settings")).props("flat round dense color=white") \
            .tooltip(ctx.t("nav.settings"))
        if ctx.multi_user:
            _user_menu(ctx)

    with ui.left_drawer(value=True, bordered=True).classes("p-1").props("width=290 breakpoint=900") as drawer:
        _menu(ctx, active)

    if ctx.multi_user:
        # an open page of a blocked / deleted account, or after a password change elsewhere, goes to the login
        def check_session() -> None:
            if state.auth.current_user(ctx.storage) is None:
                ui.navigate.to("/login")
        ui.timer(SESSION_CHECK_S, check_session)

    ctx.windows = TableWindows(ctx)
    from .erd import save_user_positions
    ui.on("erd_pos", lambda e: save_user_positions(ctx, e.args))
    ui.on("fav_toggle", lambda e: ctx.set_favorite(*_fav_args(e.args)))  # star in the menu / at a heading        # tables moved in the data model
    ui.on("table_click", lambda e: ctx.windows.open(e.args if isinstance(e.args, str) else
                                                      (e.args[0] if e.args else "")))
    if state.engine_error:
        notify_error(ctx, "E1002", "db.fallback", warning=True, error=state.engine_error)
    _bundled_notices(ctx, state)
    start_id = state.extra.get("onedrive")
    if start_id and ctx.storage.get("onedrive_warned") != start_id:
        ctx.storage["onedrive_warned"] = start_id
        ui.notify(ctx.t("app.onedrive_warning"), type="warning", multi_line=True, timeout=0,
                  close_button=ctx.t("common.close"))

    with ui.column().classes("content-col gap-1 px-2 pb-16"):
        yield ctx
