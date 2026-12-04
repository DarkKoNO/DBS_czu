"""Update check against GitHub for start.py (standard library only).

Two ways, chosen automatically:
- the folder is a git clone (.git exists and git is installed): `git fetch`, then a fast-forward merge.
  Works with private repositories, because git uses the credentials stored on the computer.
- otherwise (downloaded as a ZIP): the GitHub API. The files of the latest commit are compared with the
  local files by their git blob hash, so no version file is needed; an update downloads the ZIP of that
  commit and replaces only the files that differ. Only works for public repositories.

Never touched: config.toml (local settings), data/, .venv/, secrets.toml and every other file that is
not part of the repository. Every network failure means "could not check" and the start goes on.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

TIMEOUT_S = 8
USER_AGENT = "sql-trainer-updater"
KEEP = {"config.toml"}                         # files the user may edit locally: never overwritten
MANAGED_DIRS = ("app", "content", "i18n", "tests")   # extra files in these folders are removed on update
SKIP_PARTS = {"__pycache__", ".pytest_cache"}


@dataclass
class UpdateInfo:
    method: str                    # "git" | "zip"
    available: bool
    local: str = ""                # short description of the local version
    remote: str = ""               # short description of the latest version
    message: str = ""              # commit message of the latest version
    changed: list[str] = field(default_factory=list)    # zip: files to write
    removed: list[str] = field(default_factory=list)    # zip: files to delete
    sha: str = ""                  # zip: commit to download
    note: str = ""                 # why the update cannot be applied automatically


class UpdateError(Exception):
    pass


# ------------------------------------------------------------------ settings
def load_settings(root: Path) -> dict:
    """[update] from config.toml, overridable by SQLTRAINER_UPDATE_<KEY>."""
    settings = {"check": True, "mode": "ask", "repo": "DarkKoNO/DBS_czu", "branch": "master"}
    try:
        import tomllib
        with open(root / "config.toml", "rb") as f:
            settings.update(tomllib.load(f).get("update", {}))
    except (OSError, ValueError, ImportError):
        pass
    for key in settings:
        env = os.environ.get(f"SQLTRAINER_UPDATE_{key.upper()}")
        if env is not None:
            settings[key] = env
    if isinstance(settings["check"], str):
        settings["check"] = settings["check"].strip().lower() not in ("0", "false", "no", "off")
    settings["mode"] = str(settings["mode"]).strip().lower()
    return settings


# ------------------------------------------------------------------ git clone
def _git(root: Path, *args: str, timeout: float = 30) -> subprocess.CompletedProcess:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}   # never ask for a password
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=timeout, env=env,
                          encoding="utf-8", errors="replace")


def is_git_clone(root: Path) -> bool:
    if not (root / ".git").exists() or shutil.which("git") is None:
        return False
    try:
        return _git(root, "rev-parse", "--is-inside-work-tree").stdout.strip() == "true"
    except (OSError, subprocess.SubprocessError):
        return False


def check_git(root: Path, branch: str) -> UpdateInfo:
    try:
        current = _git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        if current != branch:
            raise UpdateError(f"the folder is on branch {current!r}, updates follow {branch!r}")
        fetch = _git(root, "fetch", "--quiet", "origin", branch, timeout=40)
        if fetch.returncode != 0:
            raise UpdateError((fetch.stderr or "git fetch failed").strip().splitlines()[-1])
        behind = int(_git(root, "rev-list", "--count", f"HEAD..origin/{branch}").stdout.strip() or 0)
        ahead = int(_git(root, "rev-list", "--count", f"origin/{branch}..HEAD").stdout.strip() or 0)
        local = _git(root, "log", "-1", "--format=%h %cs").stdout.strip()
        remote = _git(root, "log", "-1", "--format=%h %cs", f"origin/{branch}").stdout.strip()
        message = _git(root, "log", "-1", "--format=%s", f"origin/{branch}").stdout.strip()
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        raise UpdateError(str(e)) from e
    info = UpdateInfo("git", behind > 0, local, remote, message)
    if behind and ahead:
        info.note = f"this folder has {ahead} own commit(s); merge the update manually (git pull)"
    return info


def apply_git(root: Path, branch: str) -> None:
    res = _git(root, "merge", "--ff-only", f"origin/{branch}", timeout=60)
    if res.returncode != 0:
        raise UpdateError((res.stderr or res.stdout or "git merge failed").strip())


# ------------------------------------------------------------------ ZIP download (GitHub API)
def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise UpdateError("repository not found or not public") from e
        if e.code == 403:
            raise UpdateError("GitHub API limit reached, try again later") from e
        raise UpdateError(f"GitHub answered {e.code}") from e
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        raise UpdateError(f"GitHub is not reachable ({getattr(e, 'reason', e)})") from e


def blob_sha(data: bytes) -> str:
    """The git blob hash of a file. Text files are hashed with LF line ends (as git stores them)."""
    if b"\0" not in data:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _managed(path: str) -> bool:
    return path not in KEEP and not (set(path.split("/")) & SKIP_PARTS)


def compare_tree(root: Path, tree: list[dict]) -> tuple[list[str], list[str]]:
    """Files whose content differs from the tree (or are missing), and files the tree no longer has."""
    remote = {t["path"]: t["sha"] for t in tree if t.get("type") == "blob" and _managed(t["path"])}
    changed = []
    for path, sha in sorted(remote.items()):
        local = root / path
        try:
            if blob_sha(local.read_bytes()) != sha:
                changed.append(path)
        except OSError:
            changed.append(path)
    # a kept file (config.toml) is only written when it is missing
    changed += sorted(t["path"] for t in tree if t.get("type") == "blob" and t["path"] in KEEP
                      and not (root / t["path"]).exists())
    removed = []
    for top in MANAGED_DIRS:
        base = root / top
        if not base.is_dir():
            continue
        for f in base.rglob("*"):
            rel = f.relative_to(root).as_posix()
            if f.is_file() and _managed(rel) and rel not in remote:
                removed.append(rel)
    return changed, sorted(removed)


def check_zip(root: Path, repo: str, branch: str) -> UpdateInfo:
    try:
        commit = json.loads(_get(f"https://api.github.com/repos/{repo}/commits/{branch}"))
        sha = commit["sha"]
        tree = json.loads(_get(f"https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1"))
    except (ValueError, KeyError) as e:
        raise UpdateError(f"unexpected answer from GitHub ({e})") from e
    if tree.get("truncated"):
        raise UpdateError("the repository tree is too large to compare")
    changed, removed = compare_tree(root, tree.get("tree", []))
    date = commit.get("commit", {}).get("committer", {}).get("date", "")[:10]
    message = commit.get("commit", {}).get("message", "").splitlines()[0] if commit.get("commit") else ""
    return UpdateInfo("zip", bool(changed or removed), "local files", f"{sha[:7]} {date}", message,
                      changed, removed, sha)


def apply_zip(root: Path, repo: str, info: UpdateInfo) -> None:
    data = _get(f"https://codeload.github.com/{repo}/zip/{info.sha}")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise UpdateError("the downloaded archive is damaged") from e
    names = archive.namelist()
    prefix = names[0].split("/", 1)[0] + "/" if names else ""
    wanted = set(info.changed)
    for name in names:
        rel = name[len(prefix):]
        if rel in wanted:
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + ".update-tmp")
            tmp.write_bytes(archive.read(name))
            os.replace(tmp, target)
            wanted.discard(rel)
    if wanted:
        raise UpdateError(f"{len(wanted)} file(s) missing in the downloaded archive")
    for rel in info.removed:
        try:
            (root / rel).unlink()
        except OSError:
            pass


# ------------------------------------------------------------------ entry points
def check(root: Path, settings: dict) -> UpdateInfo:
    if is_git_clone(root):
        return check_git(root, settings["branch"])
    return check_zip(root, settings["repo"], settings["branch"])


def apply(root: Path, settings: dict, info: UpdateInfo) -> None:
    if info.method == "git":
        apply_git(root, settings["branch"])
    else:
        apply_zip(root, settings["repo"], info)
