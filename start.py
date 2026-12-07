"""Bootstrap for SQL Trainer (standard library only).

1. checks the Python version and makes config.toml from config.example.toml on the first start,
2. checks GitHub for a newer version and offers to update (updater.py, [update] in config.toml),
3. finds a working virtual environment or creates one,
4. installs requirements.txt into it (if missing or changed),
5. starts the application with the interpreter from the environment.
The application itself opens the browser in local mode.

Where the environment lives:
- .venv next to this file, if it works on this computer;
- otherwise a per-computer environment outside the project folder
  (Windows: %LOCALAPPDATA%/SQLTrainer/venv). A .venv synced through OneDrive / a network drive
  points to the Python of the computer that created it and does not work elsewhere; it is left
  untouched, so it keeps working on that computer.
SQLTRAINER_VENV overrides the location.

Options (also for start.bat / start.sh): --update  update without asking · --no-update  skip the check ·
--prepare  only install (environment, packages, bundled PostgreSQL), do not start.
Every other argument is passed to the application.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

MIN_VERSION = (3, 11)
ROOT = Path(__file__).resolve().parent
REQUIREMENTS = ROOT / "requirements.txt"
PROJECT_VENV = ROOT / ".venv"


def local_venv() -> Path:
    """A per-computer environment outside the (possibly synced) project folder."""
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "SQLTrainer" / "venv"


VENV = PROJECT_VENV          # chosen in main()


def fail(message: str) -> None:
    print()
    print("=" * 70)
    print(message)
    print("=" * 70)
    sys.exit(1)


def venv_python(venv: Path | None = None) -> Path:
    venv = venv or VENV
    if os.name == "nt":
        return venv / "Scripts" / "python.exe"
    return venv / "bin" / "python"


def venv_works(venv: Path) -> bool:
    """True when the environment's interpreter really starts here (and is new enough)."""
    py = venv_python(venv)
    if not py.exists():
        return False
    try:
        out = subprocess.run([str(py), "-c", "import sys; print(sys.version_info >= %r)" % (MIN_VERSION,)],
                             capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return out.returncode == 0 and out.stdout.strip() == "True"


def choose_venv() -> Path:
    if os.environ.get("SQLTRAINER_VENV"):
        return Path(os.environ["SQLTRAINER_VENV"])
    if venv_works(PROJECT_VENV):
        return PROJECT_VENV
    if not PROJECT_VENV.exists():
        return PROJECT_VENV      # first start on a computer: create .venv in the project as usual
    local = local_venv()
    print(f"The environment {PROJECT_VENV} was created on another computer - using {local} instead.")
    return local


def _broken_config(text: str) -> bool:
    """The config.toml shipped by mistake in versions 0.3.0-0.5.1 (saved from a preview server): no browser,
    port 8091, no update check. Replaced by the template once."""
    return ("(written by the Settings page)" in text and "port = 8091" in text
            and "open_browser = false" in text and "check = false" in text)


def ensure_config(root: Path = ROOT) -> None:
    """config.toml is the user's own file (not in git, never touched by updates): made from
    config.example.toml on the first start."""
    config, example = root / "config.toml", root / "config.example.toml"
    if not example.exists():
        return
    try:
        if config.exists() and not _broken_config(config.read_text(encoding="utf-8", errors="replace")):
            return
        shutil.copyfile(example, config)
    except OSError as e:
        print(f"config.toml could not be created / nejde vytvořit: {e}")


def requirements_hash() -> str:
    return hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()


def ensure_venv() -> None:
    if venv_works(VENV):
        return
    if VENV.exists() and VENV != PROJECT_VENV:
        shutil.rmtree(VENV, ignore_errors=True)       # our own per-computer environment, broken: rebuild
    print(f"Creating virtual environment in {VENV} (Python {sys.version.split()[0]}: {sys.executable}) ...")
    try:
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    except subprocess.CalledProcessError:
        fail("Could not create the virtual environment (.venv).\n"
             "On Linux install the package python3-venv and try again.")


def ensure_packages() -> None:
    stamp = VENV / ".requirements.sha256"
    wanted = requirements_hash()
    if stamp.exists() and stamp.read_text(encoding="ascii").strip() == wanted:
        return
    print("Installing required packages - the first start takes a few minutes, please wait ...")
    print("Instaluji potřebné balíčky - první spuštění trvá několik minut, vydržte ...")
    py = str(venv_python())
    try:
        # no -q: the student sees the progress (downloads), so a slow start does not look frozen
        subprocess.run([py, "-m", "pip", "install", "--disable-pip-version-check", "--progress-bar", "on",
                        "-r", str(REQUIREMENTS)], check=True)
    except (subprocess.CalledProcessError, OSError):
        fail("Installing packages failed. Check your internet connection and run start again.\n"
             "Instalace balíčků selhala. Zkontrolujte připojení k internetu a spusťte start znovu.")
    stamp.write_text(wanted, encoding="ascii")


def yes(prompt: str) -> bool:
    try:
        answer = input(prompt).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return answer in ("", "y", "yes", "a", "ano")


def check_for_update(args: list[str]) -> list[str]:
    """Offer the latest version from GitHub. Returns the arguments for the application (own flags removed).
    After an update start.py runs again (it may have changed itself)."""
    force = "--update" in args
    skip = "--no-update" in args or os.environ.get("SQLTRAINER_SKIP_UPDATE") == "1"
    app_args = [a for a in args if a not in ("--update", "--no-update")]
    try:
        import updater
    except Exception:                       # an incomplete copy must still start
        return app_args
    settings = updater.load_settings(ROOT)
    if skip or not (force or (settings["check"] and settings["mode"] != "off")):
        return app_args
    print("Checking for updates / Kontroluji aktualizace ...", flush=True)
    try:
        info = updater.check(ROOT, settings)
    except updater.UpdateError as e:
        print(f"  Update check not possible / kontrola aktualizací nejde: {e}")
        return app_args
    if not info.available:
        print("  Up to date / Aktuální verze.")
        return app_args
    print()
    print(f"  A new version is available / Je k dispozici nová verze: {info.remote}  {info.message}")
    if info.method == "zip":
        print(f"  Files to download / souborů ke stažení: {len(info.changed)}")
    if info.note:
        print(f"  {info.note}")
        return app_args
    interactive = sys.stdin is not None and sys.stdin.isatty()
    if not force and settings["mode"] != "auto":
        if not interactive:
            print("  Run start with --update to install it / pro instalaci spusťte start s --update.")
            return app_args
        if not yes("  Update now? / Aktualizovat teď? [A/n] "):
            return app_args
    try:
        updater.apply(ROOT, settings, info)
    except updater.UpdateError as e:
        print(f"  Update failed, starting the current version / aktualizace selhala, spouštím stávající verzi: {e}")
        return app_args
    print("  Updated / Aktualizováno. Restarting / Spouštím znovu ...")
    env = {**os.environ, "SQLTRAINER_SKIP_UPDATE": "1"}
    sys.exit(subprocess.call([sys.executable, str(ROOT / "start.py"), *app_args], cwd=ROOT, env=env))


def prepare() -> int:
    """--prepare: only install (environment, packages, bundled PostgreSQL programs), do not start.
    Used when a GitHub Codespace is created (.devcontainer), so the first start is quick."""
    print("Downloading the bundled PostgreSQL / Stahuji přibalený PostgreSQL ...")
    code = ("from app.config import load_config; from app.state import make_bundled; "
            "cfg = load_config(); "
            "cfg.database['engine'] == 'bundled' and make_bundled(cfg).ensure_runtime()")
    return subprocess.call([str(venv_python()), "-c", code], cwd=ROOT)


def main() -> None:
    try:                          # messages appear in order even when the output goes to a log file
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    if sys.version_info < MIN_VERSION:
        fail(f"SQL Trainer needs Python {MIN_VERSION[0]}.{MIN_VERSION[1]} or newer, "
             f"but this is Python {sys.version.split()[0]}.\n"
             "Download a current version from https://www.python.org/downloads/ "
             "(on Windows tick 'Add python.exe to PATH').")
    os.chdir(ROOT)
    ensure_config()
    app_args = check_for_update(sys.argv[1:])
    global VENV
    VENV = choose_venv()
    VENV.parent.mkdir(parents=True, exist_ok=True)
    ensure_venv()
    ensure_packages()
    if "--prepare" in app_args:
        sys.exit(prepare())
    print("Starting SQL Trainer ... / Spouštím SQL Trainer ...")
    try:
        code = subprocess.call([str(venv_python()), "-m", "app.main", *app_args], cwd=ROOT)
    except KeyboardInterrupt:
        code = 0
    sys.exit(code)


if __name__ == "__main__":
    main()
