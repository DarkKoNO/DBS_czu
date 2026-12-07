"""Stops the bundled PostgreSQL when the application ends in any way (standard library only).

The application stops the server itself when it closes normally (atexit / on_shutdown). But closing the console
window on Windows (the documented way to stop the application), killing it in the Task Manager or a crash ends
the process without that cleanup, and the server, a separate process started by pg_ctl, would keep running.

So after every start (or reuse) of the server the application launches this watchdog:
    python -m app.db.pg_watchdog <application pid> <postmaster pid> <pg_ctl> <cluster>
It waits until the application process is gone, then stops the server with `pg_ctl stop -m fast` - only when
postmaster.pid still names the same server (a newer start keeps running).

The watchdog is started through an intermediate process that exits at once (`spawn`), so it is not a child of
the application: killing the application's process tree does not kill the watchdog too.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_BREAKAWAY_FROM_JOB = 0x01000000
CREATE_NO_WINDOW = 0x08000000


def postmaster_pid(cluster: Path) -> int | None:
    try:
        return int((cluster / "postmaster.pid").read_text(encoding="utf-8", errors="replace").splitlines()[0])
    except (OSError, IndexError, ValueError):
        return None


def python_exe(executable: str | None = None, windows: bool | None = None) -> str:
    """Windows: pythonw.exe, the Python without a console. python.exe of a virtual environment is only a
    launcher that starts the real Python as another process; detached from any console, that one would open
    a new, empty console window. (Parameters for the tests, which also run on Linux.)"""
    executable = executable or sys.executable
    windows = os.name == "nt" if windows is None else windows
    exe = Path(executable)
    if windows and exe.name.lower() == "python.exe":
        windowless = exe.with_name("pythonw.exe")
        if windowless.exists():
            return str(windowless)
    return executable


def _popen_detached(args: list[str]) -> None:
    kw: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
                "close_fds": True, "cwd": str(Path(__file__).resolve().parents[2])}
    if os.name == "nt":
        flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        try:            # out of a job object that kills its processes together (some terminals use one)
            subprocess.Popen(args, creationflags=flags | CREATE_BREAKAWAY_FROM_JOB, **kw)
            return
        except OSError:
            pass
        subprocess.Popen(args, creationflags=flags, **kw)
    else:
        subprocess.Popen(args, start_new_session=True, **kw)


def spawn(pg_ctl: Path, cluster: Path, app_pid: int | None = None) -> bool:
    """Launch the watchdog for the server now running in `cluster`. Never raises; False when not launched."""
    try:
        pid = postmaster_pid(cluster)
        if pid is None:
            return False
        _popen_detached([python_exe(), "-m", "app.db.pg_watchdog", "--launch", str(app_pid or os.getpid()),
                         str(pid), str(pg_ctl), str(cluster)])
        return True
    except Exception:
        return False


def _wait_windows(pid: int) -> None:
    import ctypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = ctypes.c_void_p
    handle = kernel32.OpenProcess(0x00100000, False, pid)          # SYNCHRONIZE
    if not handle:                                                  # already gone
        return
    try:
        kernel32.WaitForSingleObject(ctypes.c_void_p(handle), 0xFFFFFFFF)
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(handle))


def _alive_posix(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def wait_for_exit(pid: int) -> None:
    if os.name == "nt":
        _wait_windows(pid)
        return
    while _alive_posix(pid):
        time.sleep(2)


def watch(app_pid: int, server_pid: int, pg_ctl: Path, cluster: Path) -> None:
    wait_for_exit(app_pid)
    time.sleep(1)               # a normal close stops the server itself; give it the moment
    if postmaster_pid(cluster) != server_pid:
        return                  # already stopped, or another start runs its own server now
    kw = {"creationflags": CREATE_NO_WINDOW} if os.name == "nt" else {}
    subprocess.run([str(pg_ctl), "stop", "-D", str(cluster), "-m", "fast", "-w", "-t", "60"],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   timeout=90, **kw)


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--launch":       # the intermediate process: start the real watchdog and exit
        _popen_detached([python_exe(), "-m", "app.db.pg_watchdog", *argv[1:]])
        return 0
    app_pid, server_pid, pg_ctl, cluster = int(argv[0]), int(argv[1]), Path(argv[2]), Path(argv[3])
    try:
        watch(app_pid, server_pid, pg_ctl, cluster)
    except Exception:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
