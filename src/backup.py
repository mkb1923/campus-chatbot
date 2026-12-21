"""Safe database backup and restore.

* ``make_backup`` copies the live database with SQLite's online backup API (consistent even while the
  site is used) and returns the bytes of a normal SQLite file.
* ``check_backup`` looks at an uploaded file BEFORE anything is changed: it must be a SQLite database,
  pass ``PRAGMA integrity_check``, come from this or an older schema, contain the expected tables and at
  least one active super administrator.
* ``restore`` first writes a safety copy of the current database next to it, then replaces the contents
  of the live database with the backup (SQLite backup API) and migrates it to the current schema.

A backup contains password hashes and analytics: it must be stored like a secret.
"""

from __future__ import annotations

import contextlib
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from src import db

SQLITE_MAGIC = b"SQLite format 3\x00"
REQUIRED_TABLES = {"meta", "intents", "categories", "admin_users", "admin_sessions", "audit_events"}


class BackupError(Exception):
    def __init__(self, problems: List[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def make_backup(conn: sqlite3.Connection) -> bytes:
    fd, name = tempfile.mkstemp(suffix=".db", prefix="campusbot-backup-")
    os.close(fd)
    try:
        target = sqlite3.connect(name)
        try:
            conn.backup(target)
        finally:
            target.close()
        return Path(name).read_bytes()
    finally:
        _remove(name)


def _remove(name: str) -> None:
    for suffix in ("", "-wal", "-shm"):
        with contextlib.suppress(OSError):
            os.unlink(name + suffix)


def check_backup(path: str) -> List[str]:
    """Problems found in a candidate backup file (an empty list means it can be restored)."""
    with open(path, "rb") as handle:
        if handle.read(16) != SQLITE_MAGIC:
            return ["the file is not a SQLite database"]
    try:
        conn = sqlite3.connect("file:%s?mode=ro" % Path(path).as_posix(), uri=True)
    except sqlite3.Error:
        return ["the file cannot be opened"]
    try:
        conn.row_factory = sqlite3.Row
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            return ["the database failed the integrity check"]
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version < 1 or version > db.SCHEMA_VERSION:
            return ["unsupported schema version %d (this program supports 1-%d)" % (version, db.SCHEMA_VERSION)]
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        missing = REQUIRED_TABLES - tables
        if missing:
            return ["missing tables: " + ", ".join(sorted(missing))]
        role = "role='super_admin' AND " if version >= 2 else ""
        if not conn.execute("SELECT 1 FROM admin_users WHERE %sdisabled=0 LIMIT 1" % role).fetchone():
            return ["the backup has no active administrator, you would be locked out"]
        return []
    except sqlite3.Error as error:
        return ["the database could not be read: %s" % type(error).__name__]
    finally:
        conn.close()


def restore(conn: sqlite3.Connection, db_path: str, backup_path: str) -> str:
    """Replace the live database with the backup. Returns the path of the safety copy."""
    problems = check_backup(backup_path)
    if problems:
        raise BackupError(problems)
    folder = Path(db_path).parent / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    safety = folder / ("before-restore-%s.db" % datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    safety.write_bytes(make_backup(conn))
    try:                                    # the copy holds password hashes: owner only
        os.chmod(folder, 0o700)
        os.chmod(safety, 0o600)
    except OSError:
        pass                                # e.g. a file system without permissions
    source = sqlite3.connect("file:%s?mode=ro" % Path(backup_path).as_posix(), uri=True)
    try:
        source.backup(conn)
    finally:
        source.close()
    db.migrate(conn)
    from src.evidence import migrate
    migrate(conn)
    conn.execute("DELETE FROM admin_sessions")              # everybody signs in again
    return str(safety)
