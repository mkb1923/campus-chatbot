"""Privacy-preserving usage statistics.

What is stored for each chat turn (table ``chat_events``): time, language, the
kind of answer, the topic and category, the confidence, how long the answer
took and whether a typo was corrected. It does **not** store the message
text, the answer text, an IP address, a session id or anything that links
events to a person. Feedback (thumbs up/down) is linked only to the anonymous
event. Optionally (``CAMPUS_BOT_STORE_UNANSWERED=1``) the *redacted* and
shortened text of unanswered questions is kept so administrators can improve
the knowledge base; this is off by default.

All numbers shown in the admin dashboard are computed from these rows. If
there are none, the functions return zeros and empty lists, never invented data.
"""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence

from src.conversation_log import redact
from src.db import utc_now

ANSWERED = ("answer", "followup", "multi")
MAX_RANGE_DAYS = 366
UNANSWERED_TEXT_CHARS = 120


def record_event(conn: sqlite3.Connection, *, lang: str, kind: str, intent_tag: Optional[str],
                 category: Optional[str], context_category: Optional[str], confidence: str,
                 confidence_score: float, response_ms: float, corrected: bool,
                 text_if_unanswered: Optional[str] = None) -> int:
    """Store one anonymous chat event and return its id."""
    ts = utc_now()
    event_id = conn.execute(
        "INSERT INTO chat_events(ts, day, lang, kind, intent_tag, category_slug, context_category, confidence, "
        "confidence_score, response_ms, corrected) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (ts, ts[:10], lang, kind, intent_tag, category, context_category, confidence,
         round(float(confidence_score), 3), round(float(response_ms), 2), 1 if corrected else 0)).lastrowid
    if text_if_unanswered and kind == "fallback":
        conn.execute("INSERT INTO unanswered_texts(event_id, text) VALUES (?,?)",
                     (event_id, redact(text_if_unanswered.strip())[:UNANSWERED_TEXT_CHARS]))
    return event_id


def set_feedback(conn: sqlite3.Connection, event_id: int, rating: int) -> bool:
    """Save thumbs up (1) or down (-1) for an event; a second vote replaces the first."""
    if rating not in (-1, 1) or not conn.execute("SELECT 1 FROM chat_events WHERE id = ?", (event_id,)).fetchone():
        return False
    conn.execute("INSERT INTO feedback(event_id, rating, ts) VALUES (?,?,?) "
                 "ON CONFLICT(event_id) DO UPDATE SET rating = excluded.rating, ts = excluded.ts",
                 (event_id, rating, utc_now()))
    return True


def clear_all(conn: sqlite3.Connection) -> int:
    count = conn.execute("SELECT COUNT(*) FROM chat_events").fetchone()[0]
    conn.execute("DELETE FROM chat_events")          # feedback and unanswered texts cascade
    return count


def parse_range(start: Optional[str], end: Optional[str], today: Optional[date] = None) -> tuple:
    """(start_day, end_day) as 'YYYY-MM-DD'. Defaults to the last 30 days; invalid input raises ValueError."""
    today = today or datetime.now(timezone.utc).date()
    last = date.fromisoformat(end) if end else today
    first = date.fromisoformat(start) if start else last - timedelta(days=29)
    if first > last:
        raise ValueError("the start date is after the end date")
    if (last - first).days > MAX_RANGE_DAYS:
        raise ValueError("the range is longer than %d days" % MAX_RANGE_DAYS)
    return first.isoformat(), last.isoformat()


def _rows(conn: sqlite3.Connection, sql: str, params: Sequence[Any]) -> List[sqlite3.Row]:
    return conn.execute(sql, params).fetchall()


def summary(conn: sqlite3.Connection, start: str, end: str, store_unanswered: bool = False) -> Dict[str, Any]:
    """Every number of the analytics dashboard for the days start..end (inclusive)."""
    p = (start, end)
    where = "day BETWEEN ? AND ?"
    total = conn.execute("SELECT COUNT(*) FROM chat_events WHERE " + where, p).fetchone()[0]
    by_kind = {r["kind"]: r["n"] for r in _rows(conn, "SELECT kind, COUNT(*) n FROM chat_events WHERE " + where + " GROUP BY kind", p)}
    answered = sum(by_kind.get(k, 0) for k in ANSWERED)
    avg_ms = conn.execute("SELECT AVG(response_ms) FROM chat_events WHERE " + where, p).fetchone()[0]
    days = {r["day"]: r["n"] for r in _rows(conn, "SELECT day, COUNT(*) n FROM chat_events WHERE " + where + " GROUP BY day", p)}
    daily, cursor = [], date.fromisoformat(start)
    while cursor <= date.fromisoformat(end):
        daily.append({"day": cursor.isoformat(), "count": days.get(cursor.isoformat(), 0)})
        cursor += timedelta(days=1)
    fb = {r["rating"]: r["n"] for r in _rows(
        conn, "SELECT f.rating, COUNT(*) n FROM feedback f JOIN chat_events e ON e.id = f.event_id "
              "WHERE e." + where + " GROUP BY f.rating", p)}
    up, down = fb.get(1, 0), fb.get(-1, 0)
    data: Dict[str, Any] = {
        "start": start, "end": end, "total": total, "answered": answered,
        "match_rate": (answered / total) if total else 0.0,
        "fallbacks": by_kind.get("fallback", 0), "fallback_rate": (by_kind.get("fallback", 0) / total) if total else 0.0,
        "clarifications": by_kind.get("clarify", 0),
        "corrected": conn.execute("SELECT COUNT(*) FROM chat_events WHERE corrected = 1 AND " + where, p).fetchone()[0],
        "avg_response_ms": round(avg_ms, 2) if avg_ms is not None else None,
        "topics": [dict(r) for r in _rows(
            conn, "SELECT intent_tag AS tag, COUNT(*) AS count FROM chat_events WHERE intent_tag IS NOT NULL AND "
                  + where + " GROUP BY intent_tag ORDER BY count DESC, tag LIMIT 10", p)],
        "languages": [dict(r) for r in _rows(
            conn, "SELECT lang, COUNT(*) AS count FROM chat_events WHERE " + where + " GROUP BY lang ORDER BY count DESC", p)],
        "daily": daily,
        "feedback": {"up": up, "down": down, "total": up + down, "satisfaction": (up / (up + down)) if up + down else None},
        "feedback_down_topics": [dict(r) for r in _rows(
            conn, "SELECT e.intent_tag AS tag, COUNT(*) AS count FROM feedback f JOIN chat_events e ON e.id = f.event_id "
                  "WHERE f.rating = -1 AND e.intent_tag IS NOT NULL AND e." + where + " GROUP BY e.intent_tag "
                  "ORDER BY count DESC, tag LIMIT 5", p)],
        "low_confidence": [dict(r) for r in _rows(
            conn, "SELECT intent_tag AS tag, COUNT(*) AS count, ROUND(AVG(confidence_score), 2) AS avg_score "
                  "FROM chat_events WHERE confidence = 'low' AND intent_tag IS NOT NULL AND " + where +
                  " GROUP BY intent_tag ORDER BY count DESC, tag LIMIT 10", p)],
        "unanswered_by_context": [dict(r) for r in _rows(
            conn, "SELECT COALESCE(context_category, '') AS category, COUNT(*) AS count FROM chat_events "
                  "WHERE kind = 'fallback' AND " + where + " GROUP BY category ORDER BY count DESC", p)],
        "unanswered_texts": [],
    }
    if store_unanswered:
        data["unanswered_texts"] = [dict(r) for r in _rows(
            conn, "SELECT u.text AS text, COUNT(*) AS count FROM unanswered_texts u JOIN chat_events e ON e.id = u.event_id "
                  "WHERE e." + where + " GROUP BY u.text ORDER BY count DESC, u.text LIMIT 25", p)]
    return data


def _safe_cell(value: Any) -> Any:
    """Stop spreadsheet programs from running a cell that starts with = + - @ as a formula."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def to_csv(data: Dict[str, Any], table: str) -> str:
    """One table of ``summary`` as CSV text. ``table`` is one of daily, topics, languages, feedback, lowconf, unanswered."""
    tables = {
        "daily": (("day", "questions"), [(r["day"], r["count"]) for r in data["daily"]]),
        "topics": (("topic", "questions"), [(r["tag"], r["count"]) for r in data["topics"]]),
        "languages": (("language", "questions"), [(r["lang"], r["count"]) for r in data["languages"]]),
        "feedback": (("rating", "count"), [("up", data["feedback"]["up"]), ("down", data["feedback"]["down"])]),
        "lowconf": (("topic", "low_confidence_answers", "avg_confidence"),
                    [(r["tag"], r["count"], r["avg_score"]) for r in data["low_confidence"]]),
        "unanswered": (("previous_topic_category", "unanswered_questions"),
                       [(r["category"] or "(no previous topic)", r["count"]) for r in data["unanswered_by_context"]]),
    }
    if table not in tables:
        raise ValueError("unknown table")
    header, rows = tables[table]
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    for row in rows:
        writer.writerow([_safe_cell(cell) for cell in row])
    return out.getvalue()
