"""Bootstrap for SQL Trainer (standard library only).

1. checks the Python version,
2. creates the virtual environment .venv (if missing),
3. installs requirements.txt into it (if missing or changed),
4. starts the application with the interpreter from .venv.
The application itself opens the browser in local mode.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

MIN_VERSION = (3, 11)
ROOT = Path(__file__).resolve().parent
VENV = Path(os.environ.get("SQLTRAINER_VENV", ROOT / ".venv"))
REQUIREMENTS = ROOT / "requirements.txt"
STAMP = VENV / ".requirements.sha256"


def fail(message: str) -> None:
    print()
    print("=" * 70)
    print(message)
    print("=" * 70)
    sys.exit(1)


def venv_python() -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def requirements_hash() -> str:
    return hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()


def ensure_venv() -> None:
    if venv_python().exists():
        return
    print(f"Creating virtual environment in {VENV} ...")
    try:
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    except subprocess.CalledProcessError:
        fail("Could not create the virtual environment (.venv).\n"
             "On Linux install the package python3-venv and try again.")


def ensure_packages() -> None:
    wanted = requirements_hash()
    if STAMP.exists() and STAMP.read_text(encoding="ascii").strip() == wanted:
        return
    print("Installing required packages (first start takes a minute) ...")
    py = str(venv_python())
    try:
        subprocess.run([py, "-m", "pip", "install", "--disable-pip-version-check", "-q",
                        "-r", str(REQUIREMENTS)], check=True)
    except subprocess.CalledProcessError:
        fail("Installing packages failed. Check your internet connection and run start again.")
    STAMP.write_text(wanted, encoding="ascii")


def main() -> None:
    if sys.version_info < MIN_VERSION:
        fail(f"SQL Trainer needs Python {MIN_VERSION[0]}.{MIN_VERSION[1]} or newer, "
             f"but this is Python {sys.version.split()[0]}.\n"
             "Download a current version from https://www.python.org/downloads/ "
             "(on Windows tick 'Add python.exe to PATH').")
    os.chdir(ROOT)
    ensure_venv()
    ensure_packages()
    print("Starting SQL Trainer ... (close this window to stop it)")
    try:
        code = subprocess.call([str(venv_python()), "-m", "app.main", *sys.argv[1:]], cwd=ROOT)
    except KeyboardInterrupt:
        code = 0
    sys.exit(code)


if __name__ == "__main__":
    main()
