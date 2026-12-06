"""Bundled PostgreSQL for local mode (docs/DB_PLAN.md, phases 2 and 3).

The application downloads the zonky "embedded-postgres-binaries" package from Maven Central (SHA-1 pinned
below AND compared with the published .sha1), unpacks it to runtime/postgres-<version>/ and keeps the database
cluster in data/postgres/<major>/. The server listens on 127.0.0.1 only, with a generated password
(data/postgres/password) and English messages. `BundledServer.start()` returns the connection parameters for a
normal PostgresEngine; on any failure it raises `BundledError` with an error code and the caller falls back
to SQLite (state.build_engine).

Phase 3: a cluster of an older major version (data/postgres/18 while the application bundles 19) is moved
over while both versions run: the package has no pg_dump, so app/db/pg_transfer.py copies the user schemas (my
database, example copies, usage table); the teaching schema is created anew. Row and object counts are compared
and the old cluster is renamed to <major>.zaloha. On any failure only the new, incomplete cluster is deleted and
the old version keeps running (E7011). A new minor version only replaces runtime/.

The programs live in runtime/ of the application, or per computer when that path has diacritics (initdb fails
there, see default_runtime_dir). The data folder may have diacritics and spaces.

Never pipe the output of pg_ctl: the server inherits the handles and the pipe never closes (seen in the
experiment). Output goes to files in data/postgres/.
"""
from __future__ import annotations

import hashlib
import os
import platform
import secrets
import shutil
import socket
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

PG_VERSION = "19.0.0"            # the bundled version (a new one comes with an application update)

# SHA-1 of the packages (from Maven Central, pinned here so a changed file on the server is refused)
PACKAGES: dict[tuple[str, str], str] = {
    ("19.0.0", "windows-amd64"): "7a3447f5fcfd7e47ee781b4584215d8c41859641",
    ("19.0.0", "linux-amd64"): "904d355b390e4835254240aeae9fd5ecea544290",
    ("19.0.0", "linux-arm64v8"): "330f07217882ee5bfd3fe44c2485fdb848e9d35c",
    ("19.0.0", "darwin-arm64v8"): "d8101a085b36f360e176e84d5c88460006bdd5b1",
    ("19.0.0", "darwin-amd64"): "6c181c84e3929596813e6eccb5ccb4b344ffd027",
    # previous major version: needed to move an older cluster over (phase 3) and for its test
    ("18.7.0", "windows-amd64"): "b873f6668772e4a93243247e247a161716f4038e",
    ("18.7.0", "linux-amd64"): "0144780c9a700f4400664256b52e5e9ceb8c6807",
    ("18.7.0", "linux-arm64v8"): "1daf1e92613fa97c3d9a77a1317b49a288677230",
    ("18.7.0", "darwin-arm64v8"): "fbd8d39209599eb083f678e14dc6a09122f30d68",
    ("18.7.0", "darwin-amd64"): "b4beb2ca515ecc422471f6b4e5ca197878dfc076",
}
MAVEN = ("https://repo1.maven.org/maven2/io/zonky/test/postgres/embedded-postgres-binaries-{plat}/{ver}/"
         "embedded-postgres-binaries-{plat}-{ver}.jar")
PORT_SPARES = 10                 # 54329, then 54330-54339
MIN_FREE_BYTES = 250 * 1024 * 1024
DATABASE = "sqltrainer"
USER = "postgres"
BACKUP_SUFFIX = ".zaloha"


class BundledError(Exception):
    """A failure of the bundled server. `code` = error code (app/errors.py), `key` = i18n key of the reason."""

    def __init__(self, code: str, key: str, detail: str = "") -> None:
        super().__init__(f"{code} {key}: {detail}" if detail else f"{code} {key}")
        self.code = code
        self.key = key
        self.detail = detail


class _PackageError(Exception):
    """A broken / unexpected package (reported as one error code in ensure_runtime)."""


class _UpgradeError(Exception):
    """A step of moving to a new major version failed (reported as one error code in _start)."""

    def __init__(self, key: str, detail: str) -> None:
        super().__init__(f"{key}: {detail}")
        self.key = key
        self.detail = detail


def _no_package(what: str) -> BundledError:
    """No pinned package for this version / platform (e.g. an unusual processor)."""
    return BundledError("E7008", "bundled.reason_no_package", what)


@dataclass
class ServerInfo:
    host: str
    port: int
    database: str
    user: str
    password: str
    version: str                  # full version of the running programs, e.g. "19.0.0"


def platform_id() -> str:
    machine = platform.machine().lower()
    arm = machine in ("arm64", "aarch64")
    if sys.platform == "win32":
        return "windows-amd64"
    if sys.platform == "darwin":
        return "darwin-arm64v8" if arm else "darwin-amd64"
    return "linux-arm64v8" if arm else "linux-amd64"


def _vkey(version: str) -> tuple[int, ...]:
    return tuple(int(x) if x.isdigit() else 0 for x in version.split("."))


def version_for_major(major: str) -> str | None:
    """The newest pinned version of a major version (for an older cluster whose programs are missing)."""
    plat = platform_id()
    found = [v for (v, p) in PACKAGES if p == plat and v.split(".")[0] == major]
    return max(found, key=_vkey, default=None)


def default_runtime_dir(root: Path) -> Path:
    """runtime/ in the application folder; outside it when the path is not plain ASCII.

    initdb fails when the PROGRAMS are in a folder with diacritics ("Databáze"): the path of share/ gets into
    the UTF-8 catalog in the Windows code page ("invalid byte sequence for encoding UTF8"). The data folder may
    contain diacritics. Like the venv (start.py), the programs then live per computer: they can always be
    downloaded again, nothing of the user is there.
    """
    runtime = Path(root) / "runtime"
    if str(runtime.resolve()).isascii():
        return runtime
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "SQLTrainer" / "runtime"


def _env() -> dict[str, str]:
    """English messages of the PostgreSQL programs (initdb, pg_ctl) regardless of the Windows language."""
    return {**os.environ, "LC_ALL": "C", "LC_MESSAGES": "C", "LANG": "C", "LANGUAGE": "en"}


def _exe(bin_dir: Path, name: str) -> str:
    return str(bin_dir / (name + ".exe" if sys.platform == "win32" else name))


def _no_window() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0)


def port_free(port: int) -> bool:
    """True when nothing listens on 127.0.0.1:port (exclusive bind on Windows, so a listener is not shared)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def dir_size(path: Path) -> int:
    total = 0
    for p in path.rglob("*"):
        try:
            if p.is_file():
                total += p.stat().st_size
        except OSError:
            pass
    return total


class BundledServer:
    """Runtime programs in `runtime_dir`, clusters in `data_dir` (= data/postgres). `log` gets console lines."""

    def __init__(self, runtime_dir: Path, data_dir: Path, *, version: str = PG_VERSION, port: int = 54329,
                 start_timeout_s: float = 30, schema: str = "sql_trainer", base_url: str = MAVEN,
                 log: Callable[[str], None] | None = None) -> None:
        self.runtime_dir = Path(runtime_dir)
        self.data_dir = Path(data_dir)
        self.version = version
        self.base_port = int(port)
        self.start_timeout_s = float(start_timeout_s)
        self.schema = schema
        self.base_url = base_url
        self.log = log or (lambda line: print(line, flush=True))
        self.info: ServerInfo | None = None
        self.error: BundledError | None = None        # the last failure (shown in Settings)
        self.warning: BundledError | None = None      # e.g. an upgrade failed but the old version runs
        self.notice: tuple[str, str] | None = None    # (old major, new major) after a successful upgrade
        self.running_version: str | None = None

    # ------------------------------------------------------------------ paths
    @property
    def major(self) -> str:
        return self.version.split(".")[0]

    def cluster(self, major: str | None = None) -> Path:
        return self.data_dir / (major or self.major)

    @property
    def password_file(self) -> Path:
        return self.data_dir / "password"

    @property
    def port_file(self) -> Path:
        return self.data_dir / "port.txt"

    def bin_dir(self, version: str | None = None) -> Path:
        return self.runtime_dir / f"postgres-{version or self.version}" / "bin"

    def clusters(self) -> list[str]:
        """Major versions of the existing clusters (directories with PG_VERSION), oldest first."""
        if not self.data_dir.is_dir():
            return []
        found = [p.name for p in self.data_dir.iterdir() if p.name.isdigit() and (p / "PG_VERSION").is_file()]
        return sorted(found, key=int)

    def password(self) -> str:
        if not self.password_file.exists():
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self.password_file.write_text(secrets.token_urlsafe(24) + "\n", encoding="ascii")
        return self.password_file.read_text(encoding="ascii").strip()

    # ------------------------------------------------------------------ programs (download)
    def ensure_runtime(self, version: str | None = None) -> Path:
        """Programs of `version` in runtime/; downloaded and checked when missing. Returns the bin directory."""
        version = version or self.version
        bin_dir = self.bin_dir(version)
        if Path(_exe(bin_dir, "pg_ctl")).exists():
            return bin_dir
        plat = platform_id()
        sha1 = PACKAGES.get((version, plat))
        if sha1 is None:
            raise _no_package(f"PostgreSQL {version} for {plat}")
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(self.runtime_dir).free < MIN_FREE_BYTES:
            raise BundledError("E7003", "bundled.reason_disk", f"{MIN_FREE_BYTES // 2**20} MB")
        work = self.runtime_dir / f".download-{version}"
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir()
        try:
            url = self.base_url.format(plat=plat, ver=version)
            jar = work / "package.jar"
            self._download(url, jar, sha1)
            try:
                self._unpack(jar, work / "unpacked")
                if not Path(_exe(work / "unpacked" / "bin", "pg_ctl")).exists():
                    raise _PackageError("bin/pg_ctl missing in the package")
            except (_PackageError, zipfile.BadZipFile, tarfile.TarError, EOFError, OSError) as e:
                raise BundledError("E7007", "bundled.reason_package", str(e)) from None
            target = self.runtime_dir / f"postgres-{version}"
            shutil.rmtree(target, ignore_errors=True)
            os.replace(work / "unpacked", target)
        finally:
            shutil.rmtree(work, ignore_errors=True)
        return bin_dir

    def _download(self, url: str, target: Path, sha1: str) -> None:
        self.log(f"Downloading PostgreSQL / Stahuji PostgreSQL: {url}")
        digest = hashlib.sha1()
        try:
            with urllib.request.urlopen(url, timeout=30) as resp, target.open("wb") as out:
                total = int(resp.headers.get("Content-Length") or 0)
                done, shown = 0, -1
                while chunk := resp.read(1 << 16):
                    out.write(chunk)
                    digest.update(chunk)
                    done += len(chunk)
                    if total and (pct := done * 100 // total) // 20 != shown:
                        shown = pct // 20
                        self.log(f"  {pct:3d} %  ({done // 2**20} / {total // 2**20} MB)")
            try:          # the published checksum must agree too (a mismatch means a different file)
                with urllib.request.urlopen(url + ".sha1", timeout=30) as resp:
                    published = resp.read(200).decode("ascii", "replace").split()[0].strip().lower()
            except (urllib.error.URLError, OSError, IndexError):
                published = sha1
        except (urllib.error.URLError, OSError) as e:
            raise BundledError("E7001", "bundled.reason_download", str(getattr(e, "reason", e))) from None
        actual = digest.hexdigest()
        if actual != sha1 or published != sha1:
            target.unlink(missing_ok=True)
            raise BundledError("E7002", "bundled.reason_checksum", f"expected {sha1}, got {actual}")

    def _unpack(self, jar: Path, target: Path) -> None:
        self.log("Unpacking PostgreSQL / Rozbaluji PostgreSQL ...")
        with zipfile.ZipFile(jar) as z:
            names = [n for n in z.namelist() if n.endswith(".txz")]
            if len(names) != 1:
                raise _PackageError("no .txz in the package")
            txz = jar.parent / "postgres.txz"
            with z.open(names[0]) as src, txz.open("wb") as dst:
                shutil.copyfileobj(src, dst)
        target.mkdir()
        with tarfile.open(txz, "r:xz") as t:
            if hasattr(tarfile, "data_filter"):
                t.extractall(target, filter="data")         # no paths outside the target
            else:                                           # Python 3.11 without the filter
                for m in t.getmembers():
                    if m.name.startswith(("/", "\\")) or ".." in Path(m.name).parts:
                        raise _PackageError(f"unsafe path {m.name}")
                t.extractall(target)
        txz.unlink()

    # ------------------------------------------------------------------ cluster
    def _run(self, args: list[str], log_name: str, timeout: float = 120, env: dict | None = None) -> int:
        """Run a PostgreSQL program; its output goes to data/postgres/<log_name> (never to a pipe)."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        with (self.data_dir / log_name).open("ab") as out:
            out.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(args)}\n".encode("utf-8", "replace"))
            out.flush()
            try:
                return subprocess.run(args, stdin=subprocess.DEVNULL, stdout=out, stderr=out, timeout=timeout,
                                      env={**_env(), **(env or {})}, creationflags=_no_window()).returncode
            except subprocess.TimeoutExpired:
                return -1
            except OSError as e:          # e.g. blocked by an antivirus
                out.write(f"{e}\n".encode("utf-8", "replace"))
                return -2

    def _log_tail(self, name: "str | Path", lines: int = 3) -> str:
        try:
            text = (self.data_dir / name).read_text(encoding="utf-8", errors="replace").strip().splitlines()
        except OSError:
            return ""
        return " | ".join(text[-lines:])

    def initdb(self, bin_dir: Path, cluster: Path) -> None:
        self.log(f"Creating the database cluster / Vytvářím databázi: {cluster}")
        self.password()
        tmp = cluster.with_name(cluster.name + ".new")
        shutil.rmtree(tmp, ignore_errors=True)
        code = self._run([_exe(bin_dir, "initdb"), "-D", str(tmp), "-U", USER, "-E", "UTF8", "--no-locale",
                          "-A", "scram-sha-256", f"--pwfile={self.password_file}"], "initdb.log", timeout=180)
        if code != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            raise BundledError("E7005", "bundled.reason_initdb", self._log_tail("initdb.log"))
        with (tmp / "postgresql.conf").open("a", encoding="utf-8") as f:
            f.write("\n# SQL Trainer (app/db/bundled.py)\n"
                    "listen_addresses = '127.0.0.1'\n"
                    "lc_messages = 'C'\n"            # English messages, as at the faculty
                    "unix_socket_directories = ''\n"  # TCP only (no socket in /tmp on Linux / macOS)
                    "max_connections = 50\n")
        os.replace(tmp, cluster)

    def _status(self, bin_dir: Path, cluster: Path) -> bool:
        """True when a server of this cluster is running (pg_ctl status checks the process of postmaster.pid)."""
        return self._run([_exe(bin_dir, "pg_ctl"), "status", "-D", str(cluster)], "pg_ctl.log", timeout=30) == 0

    @staticmethod
    def _pid_port(cluster: Path) -> int | None:
        try:
            lines = (cluster / "postmaster.pid").read_text(encoding="utf-8", errors="replace").splitlines()
            return int(lines[3])
        except (OSError, IndexError, ValueError):
            return None

    def _connect(self, port: int, dbname: str = "postgres"):
        import psycopg
        return psycopg.connect(host="127.0.0.1", port=port, dbname=dbname, user=USER, password=self.password(),
                               connect_timeout=5, autocommit=True)

    def _is_ours(self, port: int, cluster: Path) -> bool:
        """Something answers on the port with our password and it is the server of our cluster: its
        postmaster.pid has the same bytes as ours (SHOW data_directory is not usable: on Windows the path
        comes in the ANSI code page, not UTF-8, and breaks decoding for a folder like "Databáze")."""
        try:
            with self._connect(port) as conn:
                theirs = conn.execute("SELECT pg_read_binary_file('postmaster.pid')").fetchone()[0]
            return bytes(theirs) == (cluster / "postmaster.pid").read_bytes()
        except Exception:
            return False

    def _candidates(self) -> list[int]:
        ports = list(range(self.base_port, self.base_port + PORT_SPARES + 1))
        try:
            saved = int(self.port_file.read_text(encoding="ascii").strip())
            if saved in ports:
                ports.remove(saved)
                ports.insert(0, saved)
        except (OSError, ValueError):
            pass
        return ports

    def _start_cluster(self, bin_dir: Path, cluster: Path) -> int:
        """Start the server of `cluster` (or reuse the one still running after a crash). Returns its port."""
        if (cluster / "postmaster.pid").exists():
            port = self._pid_port(cluster)
            if self._status(bin_dir, cluster):
                if port and self._is_ours(port, cluster):
                    self.log(f"PostgreSQL is already running on port {port} (reused) / už běží, používám ho")
                    self._watch(bin_dir, cluster)
                    return port
                self._stop_cluster(bin_dir, cluster)             # ours but not answering: restart it
            if (cluster / "postmaster.pid").exists():
                (cluster / "postmaster.pid").unlink(missing_ok=True)     # stale: no process
        port = next((p for p in self._candidates() if port_free(p)), None)
        if port is None:
            raise BundledError("E7004", "bundled.reason_port",
                               f"{self.base_port}-{self.base_port + PORT_SPARES}")
        code = self._run([_exe(bin_dir, "pg_ctl"), "start", "-D", str(cluster), "-w",
                          "-t", str(int(self.start_timeout_s)), "-l", str(cluster / "server.log"),
                          "-o", f"-p {port} -c max_wal_size=128MB -c min_wal_size=32MB"],   # small data folder
                         "pg_ctl.log", timeout=self.start_timeout_s + 15)
        if code != 0:
            reason = "bundled.reason_timeout" if code == -1 else "bundled.reason_start"
            raise BundledError("E7006", reason, self._log_tail(cluster / "server.log") or self._log_tail("pg_ctl.log"))
        self.port_file.write_text(str(port), encoding="ascii")
        self._watch(bin_dir, cluster)
        return port

    @staticmethod
    def _watch(bin_dir: Path, cluster: Path) -> None:
        """The server stops even when the application ends without its cleanup (console window closed,
        killed): app/db/pg_watchdog.py. Not in Docker, where the container ends with the application."""
        if os.environ.get("SQLTRAINER_DOCKER") == "1":
            return
        from . import pg_watchdog
        pg_watchdog.spawn(Path(_exe(bin_dir, "pg_ctl")), cluster)

    def _stop_cluster(self, bin_dir: Path, cluster: Path) -> None:
        self._run([_exe(bin_dir, "pg_ctl"), "stop", "-D", str(cluster), "-m", "fast", "-w", "-t", "60"],
                  "pg_ctl.log", timeout=90)

    def _ensure_database(self, port: int) -> None:
        with self._connect(port) as conn:
            if conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DATABASE,)).fetchone() is None:
                conn.execute(f'CREATE DATABASE "{DATABASE}"')

    # ------------------------------------------------------------------ public
    def start(self) -> ServerInfo:
        """Start (download, initdb, upgrade when needed). Raises BundledError; `self.error` keeps it."""
        self.error = self.warning = None
        self.notice = None
        try:
            info = self._start()
        except BundledError as e:
            self.error = e
            self.info = None
            raise
        except Exception as e:                  # anything unexpected still falls back to SQLite
            self.error = BundledError("E7010", "bundled.reason_unexpected", f"{type(e).__name__}: {e}")
            self.info = None
            raise self.error from e
        self.info = info
        return info

    def _start(self) -> ServerInfo:
        older = [m for m in self.clusters() if int(m) < int(self.major)]
        newer = [m for m in self.clusters() if int(m) > int(self.major)]
        if newer:            # data of a newer version than the programs (an older copy of the application)
            raise BundledError("E7009", "bundled.reason_newer", f"data/postgres/{newer[-1]}")
        if not self.cluster().exists() and older:
            try:
                return self._upgrade(older[-1])
            except Exception as e:      # any failure: stay on the old version, nothing deleted
                key = getattr(e, "key", "bundled.reason_unexpected")
                self.warning = BundledError("E7011", key, str(getattr(e, "detail", e)))
                self.log(f"Moving to PostgreSQL {self.major} failed, staying on {older[-1]}: {e}")
                return self._run_version(self._old_version(older[-1]), older[-1])
        return self._run_version(self.version, self.major)

    def _old_version(self, major: str) -> str:
        version = version_for_major(major)
        if not version:
            raise _no_package(f"PostgreSQL {major} for {platform_id()}")
        return version

    def _run_version(self, version: str, major: str) -> ServerInfo:
        bin_dir = self.ensure_runtime(version)
        cluster = self.cluster(major)
        if not cluster.exists():
            self.initdb(bin_dir, cluster)
        port = self._start_cluster(bin_dir, cluster)
        self._ensure_database(port)
        self.running_version = version
        if version == self.version:
            self._remove_old_runtimes()
        return ServerInfo("127.0.0.1", port, DATABASE, USER, self.password(), version)

    def _remove_old_runtimes(self) -> None:
        """A new minor version replaced runtime/: the other program folders can go (downloaded again if needed)."""
        clusters = set(self.clusters())
        for p in self.runtime_dir.glob("postgres-*"):
            version = p.name.removeprefix("postgres-")
            major = version.split(".")[0]
            if version == self.version or not p.is_dir() or not major.isdigit():
                continue
            # an older minor version of ours, or the programs of a major version without data any more
            if (major == self.major and _vkey(version) < _vkey(self.version)) or \
                    (int(major) < int(self.major) and major not in clusters):
                trash = p.with_name(f".delete-{p.name}")
                try:
                    os.replace(p, trash)       # fails while a server runs from it: then it simply stays
                except OSError:
                    continue
                shutil.rmtree(trash, ignore_errors=True)

    def stop(self) -> None:
        """Stop the server (when the application closes). Never raises."""
        try:
            version = self.running_version or self.version
            major = version.split(".")[0]
            bin_dir = self.bin_dir(version)
            if Path(_exe(bin_dir, "pg_ctl")).exists() and (self.cluster(major) / "postmaster.pid").exists():
                self.log("Stopping PostgreSQL / Zastavuji PostgreSQL ...")
                self._stop_cluster(bin_dir, self.cluster(major))
        except Exception:
            pass
        self.info = None

    def size(self) -> int:
        return dir_size(self.data_dir) if self.data_dir.exists() else 0

    # ------------------------------------------------------------------ phase 3: a new major version
    def _user_schemas(self, conn) -> list[str]:
        """The schemas with user data: my database and example copies (<schema>_sb_*), the usage table (_meta)."""
        return [r[0] for r in conn.execute(
            "SELECT nspname FROM pg_namespace WHERE nspname LIKE %s OR nspname = %s ORDER BY nspname",
            (self.schema + r"\_sb\_%", self.schema + "_meta")).fetchall()]

    def _user_tables(self, port: int) -> dict[str, int]:
        """Row counts of all tables and numbers of objects in the user schemas (compared after the move)."""
        from .pg_transfer import object_counts
        counts: dict[str, int] = {}
        with self._connect(port, DATABASE) as conn:
            schemas = self._user_schemas(conn)
            rows = conn.execute(
                "SELECT n.nspname, c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE c.relkind IN ('r', 'm') AND n.nspname = ANY(%s)", (schemas,)).fetchall()
            for schema, table in rows:
                n = conn.execute(f'SELECT count(*) FROM "{schema}"."{table}"').fetchone()[0]
                counts[f"{schema}.{table}"] = n
            counts.update(object_counts(conn, schemas))
        return counts

    def _upgrade(self, old_major: str) -> ServerInfo:
        """Move the user data of the cluster `old_major` into a new cluster of this version.

        Both servers run at the same time (two ports); app/db/pg_transfer.py copies the user schemas, because
        the package has no pg_dump. The teaching schema is created anew. Only the new, incomplete cluster is ever
        deleted; the old one is renamed to <major>.zaloha after the counts match.
        """
        import psycopg
        from .pg_transfer import TransferError, transfer_schemas
        from .postgres_engine import PostgresEngine
        self.log(f"Moving the data from PostgreSQL {old_major} to {self.major} / "
                 f"Převádím data z PostgreSQL {old_major} na {self.major} ...")
        old_bin = self.ensure_runtime(self._old_version(old_major))
        new_bin = self.ensure_runtime(self.version)
        old_cluster, new_cluster = self.cluster(old_major), self.cluster()
        old_port = self._start_cluster(old_bin, old_cluster)
        self._ensure_database(old_port)
        before = self._user_tables(old_port)
        new_port = None
        try:
            self.initdb(new_bin, new_cluster)
            new_port = self._start_cluster(new_bin, new_cluster)
            self._ensure_database(new_port)
            PostgresEngine(host="127.0.0.1", port=new_port, database=DATABASE, user=USER,
                           password=self.password(), schema=self.schema).initialize()
            params = dict(host="127.0.0.1", dbname=DATABASE, user=USER, password=self.password(), connect_timeout=5)
            try:
                with psycopg.connect(port=old_port, **params) as src, psycopg.connect(port=new_port, **params) as dst:
                    transfer_schemas(src, dst, self._user_schemas(src))
            except TransferError as e:
                raise _UpgradeError("bundled.step_transfer", str(e)) from None
            after = self._user_tables(new_port)
            if after != before:
                diff = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
                raise _UpgradeError("bundled.step_verify", ", ".join(diff[:5]))
        except BaseException:
            if new_port is not None:
                self._stop_cluster(new_bin, new_cluster)
            shutil.rmtree(new_cluster, ignore_errors=True)     # only the new, incomplete cluster
            raise
        self._stop_cluster(old_bin, old_cluster)
        backup = old_cluster.with_name(old_major + BACKUP_SUFFIX)
        if backup.exists():
            shutil.rmtree(backup, ignore_errors=True)
        os.replace(old_cluster, backup)
        self.notice = (old_major, self.major)
        self.running_version = self.version
        self._remove_old_runtimes()
        self.log(f"PostgreSQL data moved to {self.major}; the old cluster is kept as {backup.name} / "
                 f"data převedena, stará data jsou v {backup.name}")
        return ServerInfo("127.0.0.1", new_port, DATABASE, USER, self.password(), self.version)
