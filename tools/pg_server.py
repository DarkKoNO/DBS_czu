"""Start / stop the bundled PostgreSQL by hand (for tests and diagnostics).

    python tools/pg_server.py start     # starts it (downloads it first) and prints SQLTRAINER_TEST_PG_* lines
    python tools/pg_server.py stop
    python tools/pg_server.py env       # only the lines for a running server

PowerShell:  python tools/pg_server.py env | ForEach-Object { Invoke-Expression $_ }
bash:        eval "$(python tools/pg_server.py env --sh)"
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import load_config  # noqa: E402
from app.db.bundled import BundledServer, default_runtime_dir  # noqa: E402


def server() -> BundledServer:
    db = load_config().database
    return BundledServer(default_runtime_dir(ROOT), ROOT / "data" / "postgres", port=int(db["bundled_port"]),
                         start_timeout_s=float(db["bundled_start_timeout_s"]), schema=db["pg_schema"],
                         log=lambda line: print(line, file=sys.stderr, flush=True))


def print_env(s: BundledServer, port: int, sh: bool) -> None:
    values = {"HOST": "127.0.0.1", "PORT": str(port), "DATABASE": "sqltrainer", "USER": "postgres",
              "PASSWORD": s.password()}
    for key, value in values.items():
        name = f"SQLTRAINER_TEST_PG_{key}"
        print(f"export {name}='{value}'" if sh else f"$env:{name} = '{value}'")


def main(argv: list[str]) -> int:
    command = argv[0] if argv else "start"
    s = server()
    if command == "start":
        info = s.start()
        print_env(s, info.port, "--sh" in argv)
    elif command == "env":
        port = s._pid_port(s.cluster())
        if port is None:
            print("The bundled PostgreSQL is not running (python tools/pg_server.py start).", file=sys.stderr)
            return 1
        print_env(s, port, "--sh" in argv)
    elif command == "stop":
        s.stop()
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
