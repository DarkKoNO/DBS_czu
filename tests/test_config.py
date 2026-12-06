"""config.toml: the user's own file made from config.example.toml (the defaults); Settings never writes values
that come only from the environment."""
from __future__ import annotations

import sys
import tomllib

from app.config import DEFAULTS, ROOT, load_config

EXAMPLE = ROOT / "config.example.toml"


def _start():
    sys.path.insert(0, str(ROOT))
    import start
    return start


def test_shipped_config_has_defaults():
    """config.example.toml is what a clean install gets: browser opens, updates are checked."""
    with EXAMPLE.open("rb") as f:
        data = tomllib.load(f)
    assert data["mode"] == "local"
    assert data["server"]["port"] == DEFAULTS["server"]["port"]
    assert data["server"]["open_browser"] is True
    assert data["server"]["host"] == "127.0.0.1"
    assert data["database"]["engine"] == "bundled"
    assert data["update"]["check"] is True
    assert data["update"]["mode"] == "ask"


def test_save_does_not_write_environment(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text('[server]\nport = 8080\nopen_browser = true\n[update]\ncheck = true\n', encoding="utf-8")
    env = {"SQLTRAINER_SERVER_PORT": "8091", "SQLTRAINER_SERVER_OPEN_BROWSER": "false",
           "SQLTRAINER_UPDATE_CHECK": "false", "SQLTRAINER_MODE": "web"}
    cfg = load_config(path, env)
    assert cfg.server["port"] == 8091 and cfg.server["open_browser"] is False and cfg.is_web
    cfg.ui["font_scale"] = 1.2                      # a change made in Settings
    cfg.save()
    saved = load_config(path, {})
    assert saved.server["port"] == 8080
    assert saved.server["open_browser"] is True
    assert saved.data["update"]["check"] is True
    assert saved.mode == "local"
    assert saved.ui["font_scale"] == 1.2


def test_save_writes_a_value_changed_in_the_app(tmp_path):
    """An environment value changed in Settings since the start is the user's choice: it is written."""
    path = tmp_path / "config.toml"
    path.write_text('[database]\nengine = "bundled"\n', encoding="utf-8")
    cfg = load_config(path, {"SQLTRAINER_DATABASE_ENGINE": "sqlite"})
    cfg.database["engine"] = "postgres"
    cfg.save()
    assert load_config(path, {}).database["engine"] == "postgres"


def test_config_toml_is_not_in_git():
    """config.toml holds the user's settings: ignored by git (only the template is shipped)."""
    assert "config.toml" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()


def test_first_start_makes_config_from_template(tmp_path):
    start = _start()
    (tmp_path / "config.example.toml").write_bytes(EXAMPLE.read_bytes())
    start.ensure_config(tmp_path)
    assert (tmp_path / "config.toml").read_bytes() == EXAMPLE.read_bytes()
    (tmp_path / "config.toml").write_text('[server]\nport = 9000\n', encoding="utf-8")
    start.ensure_config(tmp_path)                       # the user's own file stays
    assert "9000" in (tmp_path / "config.toml").read_text(encoding="utf-8")


def test_broken_config_of_old_versions_is_replaced(tmp_path):
    """Versions 0.3.0-0.5.1 shipped a config.toml without the browser and the update check."""
    start = _start()
    (tmp_path / "config.example.toml").write_bytes(EXAMPLE.read_bytes())
    (tmp_path / "config.toml").write_text(
        '# SQL Trainer configuration (written by the Settings page).\nmode = "local"\n\n[server]\n'
        'host = "127.0.0.1"\nport = 8091\nopen_browser = false\n\n[update]\ncheck = false\n', encoding="utf-8")
    start.ensure_config(tmp_path)
    assert (tmp_path / "config.toml").read_bytes() == EXAMPLE.read_bytes()
