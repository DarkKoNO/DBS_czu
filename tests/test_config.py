"""config.toml: the shipped file has the defaults; Settings never writes values that come only from the environment."""
from __future__ import annotations

import tomllib

from app.config import CONFIG_PATH, DEFAULTS, load_config


def test_shipped_config_has_defaults():
    """The config.toml in the repository is what a clean install gets: browser opens, updates are checked."""
    with CONFIG_PATH.open("rb") as f:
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
