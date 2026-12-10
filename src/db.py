"""SQLite access: connections, transactions, schema creation and versioning.

* One connection per request/command (``connect``); WAL mode lets readers and
  one writer work at the same time, ``busy_timeout`` makes writers wait
  instead of failing, and foreign keys are always enforced.
* ``transaction`` wraps changes in BEGIN IMMEDIATE ... COMMIT / ROLLBACK, so a
  failed change leaves nothing half-written.
* The schema version is stored in ``PRAGMA user_version``; ``MIGRATIONS`` is a
  list of SQL scripts applied in order, each inside its own transaction.
  A database that is newer than this code is refused.
* All SQL in this project uses ``?`` parameters; the only text put into SQL
  by hand is fixed table / column names from code (never user input).
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, List, Union

MIGRATIONS: List[str] = [
    # ----- version 1 -----
    """
    CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);

    CREATE TABLE categories (
        id INTEGER PRIMARY KEY,
        slug TEXT NOT NULL UNIQUE,
        title_tr TEXT NOT NULL, title_en TEXT NOT NULL,
        icon TEXT NOT NULL DEFAULT 'info',
        position INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE intents (
        id INTEGER PRIMARY KEY,
        tag TEXT NOT NULL UNIQUE,
        category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
        title_tr TEXT NOT NULL, title_en TEXT NOT NULL,
        enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
        position INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL
    );
    CREATE INDEX idx_intents_category ON intents(category_id);
    CREATE TABLE intent_patterns (
        id INTEGER PRIMARY KEY,
        intent_id INTEGER NOT NULL REFERENCES intents(id) ON DELETE CASCADE,
        pattern TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX idx_patterns_intent ON intent_patterns(intent_id);
    CREATE TABLE intent_keywords (
        id INTEGER PRIMARY KEY,
        intent_id INTEGER NOT NULL REFERENCES intents(id) ON DELETE CASCADE,
        keyword TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX idx_keywords_intent ON intent_keywords(intent_id);
    CREATE TABLE intent_responses (
        id INTEGER PRIMARY KEY,
        intent_id INTEGER NOT NULL REFERENCES intents(id) ON DELETE CASCADE,
        lang TEXT NOT NULL CHECK (lang IN ('tr', 'en')),
        text TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX idx_responses_intent ON intent_responses(intent_id);
    CREATE TABLE intent_examples (
        id INTEGER PRIMARY KEY,
        intent_id INTEGER NOT NULL REFERENCES intents(id) ON DELETE CASCADE,
        lang TEXT NOT NULL CHECK (lang IN ('tr', 'en')),
        text TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX idx_examples_intent ON intent_examples(intent_id);
    CREATE TABLE followups (
        id INTEGER PRIMARY KEY,
        intent_id INTEGER NOT NULL REFERENCES intents(id) ON DELETE CASCADE,
        label_tr TEXT NOT NULL DEFAULT '', label_en TEXT NOT NULL DEFAULT '',
        position INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX idx_followups_intent ON followups(intent_id);
    CREATE TABLE followup_patterns (
        id INTEGER PRIMARY KEY,
        followup_id INTEGER NOT NULL REFERENCES followups(id) ON DELETE CASCADE,
        pattern TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE followup_responses (
        id INTEGER PRIMARY KEY,
        followup_id INTEGER NOT NULL REFERENCES followups(id) ON DELETE CASCADE,
        lang TEXT NOT NULL CHECK (lang IN ('tr', 'en')),
        text TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE kb_texts (
        id INTEGER PRIMARY KEY,
        kind TEXT NOT NULL CHECK (kind IN ('fallback', 'help_hint')),
        lang TEXT NOT NULL CHECK (lang IN ('tr', 'en')),
        text TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0
    );

    CREATE TABLE admin_users (
        id INTEGER PRIMARY KEY,
        username TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL,
        last_login_at TEXT,
        failed_attempts INTEGER NOT NULL DEFAULT 0,
        locked_until TEXT,
        disabled INTEGER NOT NULL DEFAULT 0 CHECK (disabled IN (0, 1))
    );
    CREATE TABLE admin_sessions (
        token_hash TEXT PRIMARY KEY,
        admin_id INTEGER NOT NULL REFERENCES admin_users(id) ON DELETE CASCADE,
        csrf_token TEXT NOT NULL,
        created_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, expires_at TEXT NOT NULL
    );
    CREATE INDEX idx_sessions_admin ON admin_sessions(admin_id);
    CREATE TABLE audit_events (
        id INTEGER PRIMARY KEY,
        ts TEXT NOT NULL,
        admin_id INTEGER REFERENCES admin_users(id) ON DELETE SET NULL,
        admin_username TEXT NOT NULL,
        action TEXT NOT NULL, entity TEXT NOT NULL DEFAULT '', entity_id TEXT NOT NULL DEFAULT '',
        detail TEXT NOT NULL DEFAULT ''
    );
    CREATE INDEX idx_audit_ts ON audit_events(ts);

    -- Anonymous usage data: no message text, no IP address, no session id.
    CREATE TABLE chat_events (
        id INTEGER PRIMARY KEY,
        ts TEXT NOT NULL, day TEXT NOT NULL,
        lang TEXT NOT NULL, kind TEXT NOT NULL,
        intent_tag TEXT, category_slug TEXT, context_category TEXT,
        confidence TEXT NOT NULL, confidence_score REAL NOT NULL DEFAULT 0,
        response_ms REAL NOT NULL DEFAULT 0, corrected INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX idx_events_day ON chat_events(day);
    CREATE INDEX idx_events_intent ON chat_events(intent_tag);
    CREATE TABLE feedback (
        event_id INTEGER PRIMARY KEY REFERENCES chat_events(id) ON DELETE CASCADE,
        rating INTEGER NOT NULL CHECK (rating IN (-1, 1)),
        ts TEXT NOT NULL
    );
    -- Only filled when the operator turns on CAMPUS_BOT_STORE_UNANSWERED (redacted, cut text).
    CREATE TABLE unanswered_texts (
        event_id INTEGER PRIMARY KEY REFERENCES chat_events(id) ON DELETE CASCADE,
        text TEXT NOT NULL
    );
    """,
    # ----- version 2 (V3): roles, knowledge-base history, campus service modules -----
    """
    ALTER TABLE admin_users ADD COLUMN role TEXT NOT NULL DEFAULT 'super_admin'
        CHECK (role IN ('super_admin', 'editor', 'analyst'));
    CREATE TABLE kb_versions (
        id INTEGER PRIMARY KEY,
        kb_version INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        username TEXT NOT NULL DEFAULT '',
        summary TEXT NOT NULL DEFAULT '',
        data TEXT NOT NULL
    );
    CREATE TABLE announcements (
        id INTEGER PRIMARY KEY,
        title_tr TEXT NOT NULL, title_en TEXT NOT NULL,
        body_tr TEXT NOT NULL DEFAULT '', body_en TEXT NOT NULL DEFAULT '',
        pinned INTEGER NOT NULL DEFAULT 0 CHECK (pinned IN (0, 1)),
        published INTEGER NOT NULL DEFAULT 1 CHECK (published IN (0, 1)),
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    );
    CREATE TABLE campus_events (
        id INTEGER PRIMARY KEY,
        kind TEXT NOT NULL CHECK (kind IN ('academic', 'event')),
        title_tr TEXT NOT NULL, title_en TEXT NOT NULL,
        starts_on TEXT NOT NULL, ends_on TEXT NOT NULL DEFAULT '',
        place TEXT NOT NULL DEFAULT '',
        note_tr TEXT NOT NULL DEFAULT '', note_en TEXT NOT NULL DEFAULT '',
        published INTEGER NOT NULL DEFAULT 1 CHECK (published IN (0, 1)),
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    );
    CREATE INDEX idx_campus_events_date ON campus_events(starts_on);
    CREATE TABLE faq_items (
        id INTEGER PRIMARY KEY,
        question_tr TEXT NOT NULL, question_en TEXT NOT NULL,
        answer_tr TEXT NOT NULL, answer_en TEXT NOT NULL,
        topic TEXT NOT NULL DEFAULT '',
        published INTEGER NOT NULL DEFAULT 1 CHECK (published IN (0, 1)),
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    );
    -- Support tickets keep as little personal data as possible: the contact field is optional free text.
    CREATE TABLE tickets (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        category TEXT NOT NULL DEFAULT 'other',
        subject TEXT NOT NULL, message TEXT NOT NULL,
        contact TEXT NOT NULL DEFAULT '',
        lang TEXT NOT NULL DEFAULT 'tr',
        status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'resolved', 'closed')),
        reply TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL, updated_at TEXT NOT NULL
    );
    CREATE INDEX idx_tickets_status ON tickets(status)
    """,
]
SCHEMA_VERSION = len(MIGRATIONS)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect(path: Union[str, Path]) -> sqlite3.Connection:
    """Open a connection (autocommit mode; use ``transaction`` for changes)."""
    conn = sqlite3.connect(str(path), timeout=10, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 10000")
    if str(path) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """BEGIN IMMEDIATE ... COMMIT, or ROLLBACK when the block raises.

    Inside an open transaction the block becomes a SAVEPOINT, so transactions can be nested safely.
    """
    nested = conn.in_transaction
    name = "sp_%x" % id(conn) if nested else ""
    conn.execute("SAVEPOINT " + name if nested else "BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK TO " + name if nested else "ROLLBACK")
        if nested:
            conn.execute("RELEASE " + name)
        raise
    else:
        conn.execute("RELEASE " + name if nested else "COMMIT")


def schema_version(conn: sqlite3.Connection) -> int:
    return conn.execute("PRAGMA user_version").fetchone()[0]


def migrate(conn: sqlite3.Connection) -> int:
    """Bring the database to ``SCHEMA_VERSION``. Returns the number of migrations applied."""
    current = schema_version(conn)
    if current > SCHEMA_VERSION:
        raise RuntimeError("the database was made by a newer version of this program (schema %d)" % current)
    applied = 0
    for number in range(current, SCHEMA_VERSION):
        conn.execute("BEGIN IMMEDIATE")
        try:
            # executescript would COMMIT first, so run the statements one by one
            for statement in _statements(MIGRATIONS[number]):
                conn.execute(statement)
            conn.execute("PRAGMA user_version = %d" % (number + 1))   # integer from code, not user input
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")
        applied += 1
    return applied


def _statements(script: str) -> List[str]:
    lines = [line for line in script.splitlines() if not line.strip().startswith("--")]
    return [part.strip() for part in "\n".join(lines).split(";") if part.strip()]


def init_db(path: Union[str, Path]) -> sqlite3.Connection:
    """Create the folder and the database file if needed and migrate it."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = connect(path)
    migrate(conn)
    return conn


@contextmanager
def open_db(path: Union[str, Path]) -> Iterator[sqlite3.Connection]:
    """``with open_db(path) as conn:`` creates/migrates the database and always closes the connection."""
    conn = init_db(path)
    try:
        yield conn
    finally:
        conn.close()


def get_meta(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute("INSERT INTO meta(key, value) VALUES (?, ?) "
                 "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))
