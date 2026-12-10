"""Administrator accounts, password hashing, sessions and the audit trail.

* Passwords are hashed with scrypt (standard library) and a random salt per
  password; comparison is constant-time. There are no built-in accounts: an
  administrator is created with ``python main.py --create-admin NAME``.
* Failed logins are counted per account; after ``MAX_FAILED`` failures the
  account is locked for ``LOCK_MINUTES`` (the same generic message is shown,
  and a dummy hash is checked for unknown users so timing does not reveal
  which user names exist).
* A session is a random token in an HttpOnly cookie. Only its SHA-256 hash is
  stored, so a stolen database cannot be used to log in. Sessions expire after
  ``IDLE_MINUTES`` without activity or ``ABSOLUTE_HOURS`` in total, and they can
  be revoked (logout, password change).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from src.db import transaction
from src.roles import ROLES

SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 14, 8, 1
MIN_PASSWORD = 12
MAX_PASSWORD = 128
MAX_FAILED = 5
LOCK_MINUTES = 15
IDLE_MINUTES = 30
ABSOLUTE_HOURS = 8
_USERNAME = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
_COMMON = {"password1234", "123456789012", "qwertyuiop12", "administrator", "adminadmin12", "letmeinletmein"}


class AuthError(ValueError):
    def __init__(self, problems: List[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def now() -> datetime:
    """Current UTC time (a function so that tests can replace it)."""
    return datetime.now(timezone.utc)


def _stamp(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- passwords

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    return "scrypt$%d$%d$%d$%s$%s" % (SCRYPT_N, SCRYPT_R, SCRYPT_P,
                                      base64.b64encode(salt).decode(), base64.b64encode(digest).decode())


def verify_password(stored: str, password: str) -> bool:
    try:
        scheme, n, r, p, salt, digest = stored.split("$")
        if scheme != "scrypt":
            return False
        expected = base64.b64decode(digest)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=base64.b64decode(salt), n=int(n), r=int(r),
                                p=int(p), dklen=len(expected))
    except (ValueError, TypeError, MemoryError):
        return False
    return hmac.compare_digest(actual, expected)


_DUMMY_HASH = hash_password("not-a-real-password")


def password_problems(username: str, password: str) -> List[str]:
    problems = []
    if len(password) < MIN_PASSWORD:
        problems.append("the password must have at least %d characters" % MIN_PASSWORD)
    if len(password) > MAX_PASSWORD:
        problems.append("the password must have at most %d characters" % MAX_PASSWORD)
    if len(set(password)) < 6:
        problems.append("the password is too repetitive")
    if username and username.lower() in password.lower():
        problems.append("the password must not contain the user name")
    if password.lower() in _COMMON:
        problems.append("the password is too common")
    return problems


# ---------------------------------------------------------------- accounts

def create_admin(conn: sqlite3.Connection, username: str, password: str, role: str = "super_admin") -> int:
    username = username.strip()
    if role not in ROLES:
        raise AuthError(["unknown role"])
    if not _USERNAME.match(username):
        raise AuthError(["the user name must be 3-32 characters: letters, digits, . _ -"])
    problems = password_problems(username, password)
    if problems:
        raise AuthError(problems)
    if conn.execute("SELECT 1 FROM admin_users WHERE username = ?", (username,)).fetchone():
        raise AuthError(["this user name already exists"])
    try:
        return conn.execute("INSERT INTO admin_users(username, password_hash, created_at, role) VALUES (?,?,?,?)",
                            (username, hash_password(password), _stamp(now()), role)).lastrowid
    except sqlite3.IntegrityError:                      # created in parallel
        raise AuthError(["this user name already exists"]) from None


def _other_super_admins(conn: sqlite3.Connection, admin_id: int) -> int:
    return conn.execute("SELECT COUNT(*) FROM admin_users WHERE role='super_admin' AND disabled=0 AND id<>?",
                        (admin_id,)).fetchone()[0]


def set_role(conn: sqlite3.Connection, admin_id: int, role: str) -> None:
    """Change a role. The last active super administrator can never be demoted (nobody could manage users then)."""
    if role not in ROLES:
        raise AuthError(["unknown role"])
    with transaction(conn):
        row = conn.execute("SELECT role FROM admin_users WHERE id = ?", (admin_id,)).fetchone()
        if row is None:
            raise AuthError(["unknown administrator"])
        if row["role"] == "super_admin" and role != "super_admin" and not _other_super_admins(conn, admin_id):
            raise AuthError(["the last super administrator cannot be demoted"])
        conn.execute("UPDATE admin_users SET role = ? WHERE id = ?", (role, admin_id))
        conn.execute("DELETE FROM admin_sessions WHERE admin_id = ?", (admin_id,))     # new role, new login


def set_disabled(conn: sqlite3.Connection, admin_id: int, disabled: bool) -> None:
    with transaction(conn):
        row = conn.execute("SELECT role FROM admin_users WHERE id = ?", (admin_id,)).fetchone()
        if row is None:
            raise AuthError(["unknown administrator"])
        if disabled and row["role"] == "super_admin" and not _other_super_admins(conn, admin_id):
            raise AuthError(["the last super administrator cannot be disabled"])
        conn.execute("UPDATE admin_users SET disabled = ? WHERE id = ?", (1 if disabled else 0, admin_id))
        if disabled:
            conn.execute("DELETE FROM admin_sessions WHERE admin_id = ?", (admin_id,))


def set_password(conn: sqlite3.Connection, admin_id: int, new_password: str, keep_session: Optional[str] = None) -> None:
    row = conn.execute("SELECT username FROM admin_users WHERE id = ?", (admin_id,)).fetchone()
    if row is None:
        raise AuthError(["unknown administrator"])
    problems = password_problems(row["username"], new_password)
    if problems:
        raise AuthError(problems)
    with transaction(conn):
        conn.execute("UPDATE admin_users SET password_hash=?, failed_attempts=0, locked_until=NULL WHERE id=?",
                     (hash_password(new_password), admin_id))
        conn.execute("DELETE FROM admin_sessions WHERE admin_id = ? AND token_hash IS NOT ?", (admin_id, keep_session))


def authenticate(conn: sqlite3.Connection, username: str, password: str) -> Optional[sqlite3.Row]:
    """The admin row when the credentials are right and the account is usable, else None."""
    username = username.strip()[:64]
    password = password[:MAX_PASSWORD * 2]
    row = conn.execute("SELECT * FROM admin_users WHERE username = ?", (username,)).fetchone()
    moment = now()
    if row is None or row["disabled"]:
        verify_password(_DUMMY_HASH, password)           # same work as for a real user
        return None
    if row["locked_until"] and _parse(row["locked_until"]) > moment:
        verify_password(_DUMMY_HASH, password)
        return None
    if verify_password(row["password_hash"], password):
        conn.execute("UPDATE admin_users SET failed_attempts=0, locked_until=NULL, last_login_at=? WHERE id=?",
                     (_stamp(moment), row["id"]))
        return row
    # One atomic statement, so parallel failed logins cannot overwrite each other's count.
    conn.execute(
        "UPDATE admin_users SET failed_attempts = CASE WHEN failed_attempts + 1 >= ? THEN 0 ELSE failed_attempts + 1 END, "
        "locked_until = CASE WHEN failed_attempts + 1 >= ? THEN ? ELSE locked_until END WHERE id = ?",
        (MAX_FAILED, MAX_FAILED, _stamp(moment + timedelta(minutes=LOCK_MINUTES)), row["id"]))
    return None


# ---------------------------------------------------------------- sessions

def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(conn: sqlite3.Connection, admin_id: int) -> Tuple[str, str]:
    """Start a session. Returns (cookie token, CSRF token)."""
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
    moment = now()
    conn.execute("DELETE FROM admin_sessions WHERE expires_at < ?", (_stamp(moment),))
    conn.execute("INSERT INTO admin_sessions(token_hash, admin_id, csrf_token, created_at, last_seen_at, expires_at) "
                 "VALUES (?,?,?,?,?,?)", (_hash_token(token), admin_id, csrf, _stamp(moment), _stamp(moment),
                                         _stamp(moment + timedelta(hours=ABSOLUTE_HOURS))))
    return token, csrf


def get_session(conn: sqlite3.Connection, token: Optional[str]) -> Optional[Dict[str, Any]]:
    """The logged-in admin for a cookie token, or None (unknown, expired, idle or disabled)."""
    if not token or len(token) > 200:
        return None
    key = _hash_token(token)
    row = conn.execute(
        "SELECT s.*, u.username, u.disabled, u.role FROM admin_sessions s JOIN admin_users u ON u.id = s.admin_id "
        "WHERE s.token_hash = ?", (key,)).fetchone()
    if row is None:
        return None
    moment = now()
    idle_limit = _parse(row["last_seen_at"]) + timedelta(minutes=IDLE_MINUTES)
    if row["disabled"] or moment > _parse(row["expires_at"]) or moment > idle_limit:
        conn.execute("DELETE FROM admin_sessions WHERE token_hash = ?", (key,))
        return None
    conn.execute("UPDATE admin_sessions SET last_seen_at = ? WHERE token_hash = ?", (_stamp(moment), key))
    return {"admin_id": row["admin_id"], "username": row["username"], "role": row["role"], "csrf": row["csrf_token"], "key": key}


def delete_session(conn: sqlite3.Connection, token: Optional[str]) -> None:
    if token:
        conn.execute("DELETE FROM admin_sessions WHERE token_hash = ?", (_hash_token(token),))


def csrf_ok(expected: str, given: Optional[str]) -> bool:
    return bool(expected) and bool(given) and hmac.compare_digest(expected, given or "")


# ---------------------------------------------------------------- audit trail

def audit(conn: sqlite3.Connection, admin_id: Optional[int], username: str, action: str, entity: str = "",
          entity_id: Any = "", detail: str = "") -> None:
    """Record an administrative event. ``detail`` must never contain passwords or message text."""
    conn.execute("INSERT INTO audit_events(ts, admin_id, admin_username, action, entity, entity_id, detail) "
                 "VALUES (?,?,?,?,?,?,?)", (_stamp(now()), admin_id, username[:64], action[:60], entity[:40],
                                           str(entity_id)[:60], detail[:500]))
