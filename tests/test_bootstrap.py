"""The bootstrap files must run on a plain Python (they are not imported by the other tests)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_bootstrap_compiles():
    for name in ("start.py", "updater.py"):
        compile((ROOT / name).read_text(encoding="utf-8"), name, "exec")


def test_start_py_imports_without_side_effects():
    """Importing start.py (stdlib only) must not start anything."""
    code = "import sys; sys.path.insert(0, r'%s'); import start, updater; print('ok')" % ROOT
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60)
    assert out.stdout.strip() == "ok", out.stderr


def test_start_bat_has_crlf():
    """cmd.exe mis-reads labels (call :find_python) in a .bat file with LF line ends."""
    data = (ROOT / "start.bat").read_bytes()
    assert b"\r\n" in data and b"\n" not in data.replace(b"\r\n", b"")


def test_docker_files():
    """The entrypoint must keep LF line endings (a CR breaks /bin/sh in the container); the stack uses the image
    built by GitHub Actions and forces more users; the image runs the bundled PostgreSQL only."""
    import yaml
    root = Path(__file__).resolve().parent.parent
    assert b"\r" not in (root / "docker-entrypoint.sh").read_bytes()
    stack = yaml.safe_load((root / "portainer-stack.yml").read_text(encoding="utf-8"))
    svc = stack["services"]["sql-trainer"]
    assert svc["image"].startswith("ghcr.io/darkkono/dbs_czu:")
    assert svc["environment"]["SQLTRAINER_MODE"] == "web"
    compose = yaml.safe_load((root / "docker-compose.yml").read_text(encoding="utf-8"))
    ports = compose["services"]["sql-trainer"]["ports"]
    assert all(str(p).startswith("127.0.0.1:") for p in ports)   # one user: not reachable from outside
    docker = (root / "Dockerfile").read_text(encoding="utf-8")
    assert "HEALTHCHECK" in docker and "ENTRYPOINT" in docker
    assert "SQLTRAINER_DOCKER=1" in docker and "SQLTRAINER_DATABASE_ENGINE=bundled" in docker


def test_devcontainer():
    """GitHub Codespaces: the variables name real config keys, the commands use existing files and options,
    the start script keeps LF line endings."""
    import json
    import re
    from app.config import DEFAULTS
    root = Path(__file__).resolve().parent.parent
    text = (root / ".devcontainer" / "devcontainer.json").read_text(encoding="utf-8")
    dc = json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))          # JSON with comments
    names = {f"SQLTRAINER_{s}_{k}".upper() for s, v in DEFAULTS.items() if isinstance(v, dict) for k in v}
    names |= {"SQLTRAINER_UPDATE_CHECK", "SQLTRAINER_UPDATE_MODE"}         # read by updater.py ([update])
    assert set(dc["containerEnv"]) <= names
    assert "--prepare" in dc["postCreateCommand"] and "--prepare" in (root / "start.py").read_text(encoding="utf-8")
    script = dc["postAttachCommand"]["sql-trainer"].split()[-1]
    assert b"\r" not in (root / script).read_bytes()
    assert "8080" in dc["portsAttributes"] and DEFAULTS["server"]["port"] == 8080
