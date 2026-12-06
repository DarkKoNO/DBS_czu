"""Backup of the bundled PostgreSQL with pg_dump (the Docker image has it; the Windows package has not).

    docker exec sql-trainer python -m app.backup          -> data/backups/sqltrainer-<date>.dump
    docker exec sql-trainer python -m app.backup --stdout > sqltrainer.dump

Restore (into a running container, replaces the users' data):
    docker exec -i sql-trainer python -m app.backup --restore < sqltrainer.dump

The dump (pg_dump -Fc) holds the whole database: the teaching data, "my database" and example copies of
every user. Accounts, progress and settings are files in data/ (app.db, site.json): back up the whole data/
folder as well. Without pg_dump: stop the application and copy data/.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .config import ROOT, load_config


def _server_env() -> tuple[list[str], dict[str, str]]:
    """Connection arguments of the running bundled server."""
    from .db.bundled import DATABASE, USER
    from .state import make_bundled
    server = make_bundled(load_config())
    port = server._pid_port(server.cluster())
    if port is None:
        raise SystemExit("The bundled PostgreSQL is not running (start the application first).")
    args = ["-h", "127.0.0.1", "-p", str(port), "-U", USER, "-d", DATABASE]
    return args, {**os.environ, "PGPASSWORD": server.password()}


def _tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise SystemExit(f"{name} is not available here (it is in the Docker image). "
                         "Back up by stopping the application and copying the data folder.")
    return path


def _owner(path: Path) -> None:
    """Run as root by `docker exec`: the file belongs to the application user (PUID:PGID)."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        try:
            os.chown(path, int(os.environ.get("PUID", 1000)), int(os.environ.get("PGID", 1000)))
        except (OSError, ValueError):
            pass


def main(argv: list[str]) -> int:
    args, env = _server_env()
    if "--restore" in argv:
        cmd = [_tool("pg_restore"), *args, "--clean", "--if-exists", "--no-owner", "--single-transaction"]
        return subprocess.run(cmd, stdin=sys.stdin.buffer, env=env).returncode
    cmd = [_tool("pg_dump"), *args, "-Fc"]
    if "--stdout" in argv:
        return subprocess.run(cmd, stdout=sys.stdout.buffer, env=env).returncode
    out_dir = ROOT / "data" / "backups"
    out_dir.mkdir(parents=True, exist_ok=True)
    _owner(out_dir)
    target = out_dir / f"sqltrainer-{time.strftime('%Y%m%d-%H%M%S')}.dump"
    code = subprocess.run([*cmd, "-f", str(target)], env=env).returncode
    if code == 0:
        _owner(target)
        print(f"Backup: {target} ({target.stat().st_size // 1024} kB)")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
