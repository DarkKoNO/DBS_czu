"""The watchdog stops the bundled PostgreSQL once the application process is gone (app/db/pg_watchdog.py)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from app.db import pg_watchdog


def _cluster(tmp_path: Path, pid: int) -> Path:
    (tmp_path / "postmaster.pid").write_text(f"{pid}\n{tmp_path}\n0\n54329\n", encoding="utf-8")
    return tmp_path


def _run_watch(monkeypatch, tmp_path: Path, file_pid: int, server_pid: int) -> list:
    calls: list = []
    monkeypatch.setattr(pg_watchdog.subprocess, "run", lambda args, **kw: calls.append(args))
    monkeypatch.setattr(pg_watchdog.time, "sleep", lambda s: None)
    app = subprocess.Popen([sys.executable, "-c", "pass"])
    app.wait()
    pg_watchdog.watch(app.pid, server_pid, Path("pg_ctl"), _cluster(tmp_path, file_pid))
    return calls


def test_stops_its_server_after_the_application_ends(monkeypatch, tmp_path):
    calls = _run_watch(monkeypatch, tmp_path, file_pid=4321, server_pid=4321)
    assert len(calls) == 1 and calls[0][:2] == ["pg_ctl", "stop"] and "fast" in calls[0]


def test_leaves_a_newer_server_alone(monkeypatch, tmp_path):
    """postmaster.pid names another server (the application was started again): nothing is stopped."""
    assert _run_watch(monkeypatch, tmp_path, file_pid=999, server_pid=4321) == []


def test_postmaster_pid_missing(tmp_path):
    assert pg_watchdog.postmaster_pid(tmp_path) is None
    assert pg_watchdog.spawn(Path("pg_ctl"), tmp_path) is False


def test_windows_watchdog_has_no_console_window(tmp_path):
    """Windows: the watchdog runs on pythonw.exe; python.exe of a venv would open an empty console window.
    (No monkeypatching of os.name: on Linux pathlib would then build WindowsPath and fail.)"""
    (tmp_path / "python.exe").write_bytes(b"")
    exe = str(tmp_path / "python.exe")
    assert pg_watchdog.python_exe(exe, windows=False) == exe
    assert pg_watchdog.python_exe(exe, windows=True) == exe          # no pythonw.exe next to it
    (tmp_path / "pythonw.exe").write_bytes(b"")
    assert pg_watchdog.python_exe(exe, windows=True) == str(tmp_path / "pythonw.exe")
