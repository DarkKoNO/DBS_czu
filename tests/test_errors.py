"""Error codes: every code is used in exactly one place, every code used is registered, messages render."""
from __future__ import annotations

import re
from pathlib import Path

from app import i18n
from app.errors import CODES, contact_text, error_message
from app.site_settings import SiteSettings

ROOT = Path(__file__).resolve().parent.parent
CODE_RE = re.compile(r"""["\[](E\d{4})["\]]""")


def test_codes_unique_and_registered():
    used: dict[str, list[str]] = {}
    for path in (ROOT / "app").rglob("*.py"):
        if path.name == "errors.py":
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for code in CODE_RE.findall(line):
                used.setdefault(code, []).append(f"{path.relative_to(ROOT)}:{n}")
    unknown = sorted(set(used) - set(CODES))
    assert not unknown, f"codes not in app/errors.py CODES: {unknown}"
    twice = {c: places for c, places in used.items() if len(places) > 1}
    assert not twice, f"a code may be used in one place only: {twice}"
    unused = sorted(set(CODES) - set(used))
    assert not unused, f"registered but not used (remove them or use them): {unused}"


def test_message_and_contact():
    t = lambda key, **p: i18n.t(key, "cs", **p)        # noqa: E731
    msg = error_message(t, "E1001", "Nepodařilo se.", "admin@example.com")
    assert msg.startswith("[E1001] Nepodařilo se.\n") and "admin@example.com" in msg and "E1001" in msg.split("\n")[1]
    assert "E2001" in contact_text(t, "E2001", "") and "@" not in contact_text(t, "E2001", "")
    en = error_message(lambda key, **p: i18n.t(key, "en", **p), "E1001", "Failed.")
    assert "administrator" in en


def test_site_settings(tmp_path):
    s = SiteSettings(tmp_path / "site.json", {"support_email": "default@x.cz"})
    assert s.get("support_email") == "default@x.cz"
    s.set("support_email", "admin@x.cz")
    assert SiteSettings(tmp_path / "site.json").get("support_email") == "admin@x.cz"
    (tmp_path / "site.json").write_text("broken", encoding="utf-8")
    assert s.get("support_email") == "default@x.cz"
