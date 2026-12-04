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
