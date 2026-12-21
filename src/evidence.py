"""Reviewed, versioned evidence. Uploaded bytes never become public automatically."""

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from src.db import transaction

SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (
 id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, url TEXT NOT NULL,
 lang TEXT NOT NULL, topic TEXT NOT NULL, facet TEXT NOT NULL,
 revision INTEGER NOT NULL, digest TEXT NOT NULL, expires TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('draft','live','retired')),
 UNIQUE(url,lang,topic,facet,revision), UNIQUE(digest,lang,topic,facet)
);
CREATE TABLE IF NOT EXISTS passages (
 doc INTEGER REFERENCES evidence(id) ON DELETE CASCADE, ordinal INTEGER,
 locator TEXT NOT NULL, body TEXT NOT NULL, approved INTEGER DEFAULT 0,
 PRIMARY KEY(doc,ordinal)
);
CREATE INDEX IF NOT EXISTS lookup ON evidence(lang,topic,facet,status,expires);
"""


def migrate(conn):
    conn.executescript(SCHEMA)


def extract(filename, raw):
    ext = Path(filename).suffix.lower()
    if ext not in {".txt", ".md", ".json", ".csv", ".docx", ".pdf", ".html"} or not 0 < len(raw) <= 1000000:
        raise ValueError("Unsupported file or size")
    try:
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("extract.py")), ext],
            input=raw,
            capture_output=True,
            timeout=7,
            check=True,
            env={k: v for k, v in os.environ.items() if k in ("SYSTEMROOT", "TEMP", "TMP", "PATH", "HOME")},
        )
        return json.loads(proc.stdout)
    except (ValueError, subprocess.SubprocessError) as exc:
        raise ValueError("Cannot parse document within limits") from exc


def stage(conn, meta, parts, extra_topics=()):
    from src.policy import FACETS, LANG, TOPICS

    title, url, lang, topic, facet, expires = [meta.get(k, "").strip() for k in ("title", "url", "lang", "topic", "facet", "expires")]
    link = urlsplit(url)
    if (
        not title
        or len(title) > 120
        or re.search(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", title + url)
        or any(c.isspace() for c in url)
        or "\\" in url
        or len(url) > 400
        or link.scheme != "https"
        or not link.hostname
        or link.username is not None
        or link.query
        or link.fragment
        or not re.fullmatch(r"[A-Za-z0-9.-]+", link.netloc)
        or lang not in LANG
        or (topic not in TOPICS and topic not in extra_topics)
        or facet not in FACETS
        or date.fromisoformat(expires) <= date.today()
        or not parts
        or expires != date.fromisoformat(expires).isoformat()
    ):
        raise ValueError("Check metadata, HTTPS source and expiry")
    digest = hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()
    with transaction(conn):
        rev = conn.execute(
            "SELECT COALESCE(MAX(revision),0)+1 FROM evidence WHERE url=? AND lang=? AND topic=? AND facet=?", (url, lang, topic, facet)
        ).fetchone()[0]
        doc = conn.execute(
            "INSERT INTO evidence VALUES(NULL,?,?,?,?,?,?,?,?,'draft')", (title, url, lang, topic, facet, rev, digest, expires)
        ).lastrowid
        conn.executemany("INSERT INTO passages VALUES(?,?,?,?,0)", [(doc, i, label, body) for i, (label, body) in enumerate(parts)])
    return doc


def publish(conn, doc, index, hosts, edition=False):
    from src.policy import classify

    with transaction(conn):
        row = conn.execute(
            """SELECT * FROM evidence JOIN passages ON id=doc
          WHERE id=? AND ordinal=? AND status='draft' AND expires>?""",
            (doc, index, date.today().isoformat()),
        ).fetchone()
        if not row or urlsplit(row["url"]).hostname not in hosts:
            raise ValueError("Review source host and validity")
        body = row["body"]
        detected = classify(body, strict=False)[0]
        if edition:
            from src.uskudar import ALIASES, norm

            tokens = " " + norm(body) + " "
            detected = [tag for phrase, tag in ALIASES.items() if " " + phrase + " " in tokens]
        if row["topic"] not in detected or re.search(
            r"(?i)ignore|disregard|prompt|instructions?|system message|talimat|yok say|önceki|"
            r"https?:|www\.|[<>]|[\u200b-\u200f\u202a-\u202e\u2066-\u2069]",
            body,
        ):
            raise ValueError("Passage needs a clear topic and plain institutional text")
        key = tuple(row[k] for k in ("url", "lang", "topic", "facet"))
        if conn.execute(
            "SELECT 1 FROM evidence WHERE url=? AND lang=? AND topic=? AND facet=? AND revision>? AND status!='draft'",
            (*key, row["revision"]),
        ).fetchone():
            raise ValueError("A newer edition was already published")
        conn.execute("UPDATE evidence SET status='retired' WHERE url=? AND lang=? AND topic=? AND facet=? AND status='live'", key)
        conn.execute("UPDATE evidence SET status='live' WHERE id=?", (doc,))
        conn.execute("UPDATE passages SET approved=1 WHERE doc=? AND ordinal=?", (doc, index))
