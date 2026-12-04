#!/bin/sh
# SQL Trainer - start on Linux / macOS
# Options: --update (update without asking), --no-update (skip the update check)
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then
    exec python3 start.py "$@"
elif command -v python >/dev/null 2>&1; then
    exec python start.py "$@"
fi
echo "Python 3 was not found. Install Python 3.11 or newer (https://www.python.org/downloads/,"
echo "or e.g. 'sudo apt install python3 python3-venv') and run ./start.sh again."
echo "Python 3 nebyl nalezen. Nainstalujte Python 3.11 nebo novejsi a spustte ./start.sh znovu."
exit 1
