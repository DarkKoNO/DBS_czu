"""Update check of start.py (updater.py): blob hashes, tree comparison, ZIP and git updates (offline)."""
from __future__ import annotations

import io
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

import updater

HAS_GIT = shutil.which("git") is not None


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false",
                           *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


@pytest.mark.skipif(not HAS_GIT, reason="git not installed")
def test_blob_sha_matches_git(tmp_path):
    for i, data in enumerate([b"hello\n", b"", b"bin\0ary\r\n"]):
        f = tmp_path / f"f{i}"
        f.write_bytes(data)
        out = subprocess.run(["git", "hash-object", str(f)], capture_output=True, text=True, check=True).stdout
        assert updater.blob_sha(data) == out.strip()


def test_blob_sha_ignores_crlf_of_text_files():
    assert updater.blob_sha(b"a\r\nb\r\n") == updater.blob_sha(b"a\nb\n")


def _tree(files: dict[str, bytes]) -> list[dict]:
    return [{"path": p, "type": "blob", "sha": updater.blob_sha(d)} for p, d in files.items()]


def test_compare_tree(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "same.py").write_bytes(b"x = 1\n")
    (tmp_path / "app" / "old.py").write_bytes(b"x = 1\n")
    (tmp_path / "app" / "gone.py").write_bytes(b"bye\n")
    (tmp_path / "app" / "__pycache__").mkdir()
    (tmp_path / "app" / "__pycache__" / "x.pyc").write_bytes(b"\0")
    (tmp_path / "config.toml").write_bytes(b"mode = 'web'\n")         # local settings are kept
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "mine.db").write_bytes(b"\0")                 # not managed: never removed
    remote = {"app/same.py": b"x = 1\n", "app/old.py": b"x = 2\n", "app/new.py": b"n\n",
              "config.toml": b"mode = 'local'\n", "start.bat": b"@echo off\n"}
    changed, removed = updater.compare_tree(tmp_path, _tree(remote))
    assert changed == ["app/new.py", "app/old.py", "start.bat"]
    assert removed == ["app/gone.py"]


def test_missing_config_is_restored(tmp_path):
    changed, _ = updater.compare_tree(tmp_path, _tree({"config.toml": b"x\n"}))
    assert changed == ["config.toml"]


def test_apply_zip(tmp_path, monkeypatch):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "old.py").write_bytes(b"old\n")
    (tmp_path / "app" / "gone.py").write_bytes(b"bye\n")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("DBS_czu-abc/app/old.py", "new\n")
        z.writestr("DBS_czu-abc/app/new.py", "n\n")
        z.writestr("DBS_czu-abc/README.md", "unchanged\n")
    monkeypatch.setattr(updater, "_get", lambda url: buf.getvalue())
    info = updater.UpdateInfo("zip", True, changed=["app/new.py", "app/old.py"], removed=["app/gone.py"], sha="abc")
    updater.apply_zip(tmp_path, "x/y", info)
    assert (tmp_path / "app" / "old.py").read_text() == "new\n"
    assert (tmp_path / "app" / "new.py").read_text() == "n\n"
    assert not (tmp_path / "app" / "gone.py").exists()
    assert not (tmp_path / "README.md").exists()          # only the listed files are written


def test_settings_from_env(tmp_path, monkeypatch):
    (tmp_path / "config.toml").write_text('[update]\nmode = "auto"\nbranch = "main"\n', encoding="utf-8")
    monkeypatch.setenv("SQLTRAINER_UPDATE_CHECK", "false")
    s = updater.load_settings(tmp_path)
    assert s["mode"] == "auto" and s["branch"] == "main" and s["check"] is False


@pytest.mark.skipif(not HAS_GIT, reason="git not installed")
def test_git_update(tmp_path):
    origin = tmp_path / "origin"
    origin.mkdir()
    _git(origin, "init", "-q", "-b", "master")
    (origin / "a.txt").write_text("1\n")
    _git(origin, "add", ".")
    _git(origin, "commit", "-q", "-m", "first")
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "-q", str(origin), str(clone))
    assert updater.is_git_clone(clone)
    assert not updater.check_git(clone, "master").available

    (origin / "a.txt").write_text("2\n")
    _git(origin, "commit", "-q", "-am", "second version")
    info = updater.check_git(clone, "master")
    assert info.available and info.message == "second version" and not info.note
    updater.apply_git(clone, "master")
    assert (clone / "a.txt").read_text() == "2\n"
    assert not updater.check_git(clone, "master").available

    with pytest.raises(updater.UpdateError):
        updater.check_git(clone, "main")                 # another branch than the one being followed
