"""Error codes of technical errors (not mistakes in the student's SQL).

Every place in the code that shows a technical error has its OWN code, even when the text is the same as
elsewhere, so that a code reported by a user leads to exactly one place: search the code (e.g. "E1101")
in the repository. tests/test_errors.py checks that every code below is used exactly once in app/ and that
every code used is listed here.

The message tells the user to contact the administrator (e-mail from the Settings page, data/site.json)
and to quote the code and the text.

Numbering: E1xxx database / My database, E2xxx settings, E3xxx accounts and users, E4xxx content,
E5xxx data model, E6xxx example copies, E7xxx bundled PostgreSQL, E9xxx unexpected errors.
"""
from __future__ import annotations

import logging

CODES: dict[str, str] = {
    "E0000": "Not an error: the example message on the Settings page (ui/settings_page.py)",
    "E1001": "My database: wipe and load datasets failed (ui/mydb.py reload_dialog)",
    "E1002": "The configured database (PostgreSQL) is not available, SQLite is used (ui/layout.py frame)",
    "E2001": "Settings: creating / using the SQLite file failed (ui/settings_page.py use_sqlite)",
    "E2002": "Settings: PostgreSQL connection test failed (ui/settings_page.py test)",
    "E2003": "Settings: PostgreSQL – checking the schema before initialization failed (ui/settings_page.py initialize)",
    "E2004": "Settings: switching to PostgreSQL failed (ui/settings_page.py use_pg)",
    "E2005": "Settings: progress import failed – not a progress file (ui/settings_page.py on_upload)",
    "E2006": "Settings: saving the site settings failed (ui/settings_page.py save_support)",
    "E2007": "Settings: PostgreSQL initialization failed (ui/settings_page.py initialize.go)",
    "E2008": "Settings: switching more users on failed (ui/users_section.py _off.switch_on)",
    "E2009": "Settings: switching more users off failed (ui/users_section.py _on.switch_off)",
    "E2010": "Settings: saving the access from other computers failed (ui/users_section.py _network)",
    "E3001": "Users: CSV import failed (ui/account_pages.py _import_dialog)",
    "E4001": "Content: a content file of the page has errors (ui/topic_page.py)",
    "E5001": "Data model: saving the default layout failed (ui/erd_editor.py save)",
    "E6001": "Example copy: creating the user's copy on Run failed (ui/copies.py get_copy)",
    "E6002": "Example copy: Reset data failed (ui/copies.py reset_copy)",
    "E6003": "Example copy: the database file stays locked by another program, e.g. OneDrive (ui/copies.py _report)",
    "E6004": "Settings: deleting all my example copies failed (ui/settings_page.py drop_mine)",
    "E6005": "Settings: cleanup of example copies (Clean up now) failed (ui/settings_page.py clean_now)",
    "E6006": "Automatic cleanup of example copies failed; logged and shown in Settings (copies.py periodic)",
    "E6007": "Settings: saving the number of days for the cleanup of copies failed (ui/settings_page.py save_days)",
    # bundled PostgreSQL (app/db/bundled.py): shown on start (ui/layout.py frame) and in Settings; SQLite is used
    "E7001": "Bundled PostgreSQL: downloading the package failed (offline?) (db/bundled.py _download)",
    "E7002": "Bundled PostgreSQL: the checksum (SHA-1) of the package does not match (db/bundled.py _download)",
    "E7003": "Bundled PostgreSQL: not enough disk space for the programs (db/bundled.py ensure_runtime)",
    "E7004": "Bundled PostgreSQL: no free port 54329-54339 (db/bundled.py _start_cluster)",
    "E7005": "Bundled PostgreSQL: initdb failed (db/bundled.py initdb; data/postgres/initdb.log)",
    "E7006": "Bundled PostgreSQL: the server did not start / timed out (db/bundled.py _start_cluster; server.log)",
    "E7007": "Bundled PostgreSQL: the downloaded package is broken or unexpected (db/bundled.py ensure_runtime)",
    "E7008": "Bundled PostgreSQL: no package for this version / computer (db/bundled.py _no_package)",
    "E7009": "Bundled PostgreSQL: the data are from a newer PostgreSQL than this application (db/bundled.py _start)",
    "E7010": "Bundled PostgreSQL: unexpected error while starting (db/bundled.py start)",
    "E7011": "Bundled PostgreSQL: moving the data to the new major version failed, the old one runs (db/bundled.py _start)",
    "E7012": "Settings: starting the bundled PostgreSQL (Use / Try again) failed (ui/settings_page.py use_bundled)",
    "E9001": "Unexpected error in a page event (main.py on_exception)",
}

log = logging.getLogger("sqltrainer")


def contact_text(t, code: str, email: str) -> str:
    """The second line of the message: whom to contact and what to quote."""
    if email:
        return t("error.contact_email", code=code, email=email)
    return t("error.contact", code=code)


def error_message(t, code: str, text: str, email: str = "") -> str:
    """'[E1001] text' + the contact line; t = the translation function of the page (ctx.t)."""
    if code not in CODES:
        raise KeyError(f"unknown error code {code}")
    return f"[{code}] {text}\n{contact_text(t, code, email)}"


def notify_error(ctx, code: str, key: str, *, warning: bool = False, **params) -> None:
    """Show a technical error as a notification (stays until closed) and write it to the log."""
    from nicegui import ui
    text = ctx.t(key, **params)
    log.warning("%s %s", code, text)
    ui.notify(error_message(ctx.t, code, text, ctx.support_email), type="warning" if warning else "negative",
              multi_line=True, close_button=ctx.t("common.close"), timeout=0 if not warning else 12000,
              classes="st-error-note")
