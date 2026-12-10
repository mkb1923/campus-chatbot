"""Campus service modules: announcements, academic calendar, events, FAQ directory and support tickets.

The data lives in SQLite and is managed in the administration panel. All sample content is
labelled as demonstration data by the seed (``seed_demo``); nothing here is real university information.
Tickets keep as little personal data as possible: a subject, a message and an optional free-text contact.
"""

from __future__ import annotations

import re
import secrets
import sqlite3
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from src.db import transaction, utc_now

TICKET_STATUSES = ("open", "in_progress", "resolved", "closed")
TICKET_CATEGORIES = ("it", "facilities", "academic", "library", "suggestion", "other")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ModuleError(ValueError):
    def __init__(self, problems: List[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


# name, kind (text/long/date/bool/choice), required, max length
MODULES: Dict[str, Dict[str, Any]] = {
    "announcements": {
        "table": "announcements", "order": "pinned DESC, id DESC",
        "fields": [("title_tr", "text", True, 120), ("title_en", "text", True, 120), ("body_tr", "long", False, 1000),
                   ("body_en", "long", False, 1000), ("pinned", "bool", False, 0), ("published", "bool", False, 0)]},
    "calendar": {
        "table": "campus_events", "order": "starts_on, id", "where": "kind = 'academic'", "kind": "academic",
        "fields": [("title_tr", "text", True, 120), ("title_en", "text", True, 120), ("starts_on", "date", True, 10),
                   ("ends_on", "date", False, 10), ("note_tr", "long", False, 300), ("note_en", "long", False, 300),
                   ("published", "bool", False, 0)]},
    "events": {
        "table": "campus_events", "order": "starts_on, id", "where": "kind = 'event'", "kind": "event",
        "fields": [("title_tr", "text", True, 120), ("title_en", "text", True, 120), ("starts_on", "date", True, 10),
                   ("ends_on", "date", False, 10), ("place", "text", False, 120), ("note_tr", "long", False, 300),
                   ("note_en", "long", False, 300), ("published", "bool", False, 0)]},
    "faq": {
        "table": "faq_items", "order": "topic, id",
        "fields": [("question_tr", "text", True, 200), ("question_en", "text", True, 200), ("answer_tr", "long", True, 1000),
                   ("answer_en", "long", True, 1000), ("topic", "text", False, 40), ("published", "bool", False, 0)]},
}


def clean(module: str, form: Any) -> Dict[str, Any]:
    """Validate a form (anything with ``.get``) for a module. Raises ModuleError with readable problems."""
    spec, values, problems = MODULES[module], {}, []
    for name, kind, required, limit in spec["fields"]:
        raw = form.get(name, "")
        raw = raw.strip() if isinstance(raw, str) else ""
        if kind == "bool":
            values[name] = 1 if raw in ("1", "on", "yes", "true") else 0
            continue
        if required and not raw:
            problems.append("%s is required" % name)
        if len(raw) > limit:
            problems.append("%s is longer than %d characters" % (name, limit))
        if kind == "date" and raw:
            try:
                if not _DATE.match(raw):
                    raise ValueError
                datetime.strptime(raw, "%Y-%m-%d")
            except ValueError:
                problems.append("%s must be a date like 2025-09-15" % name)
        values[name] = raw
    if values.get("ends_on") and values.get("starts_on") and not problems and values["ends_on"] < values["starts_on"]:
        problems.append("ends_on is before starts_on")
    if problems:
        raise ModuleError(problems)
    return values


def list_rows(conn: sqlite3.Connection, module: str, published_only: bool = False) -> List[sqlite3.Row]:
    spec = MODULES[module]
    where = [spec["where"]] if spec.get("where") else []
    if published_only:
        where.append("published = 1")
    sql = "SELECT * FROM %s%s ORDER BY %s" % (spec["table"], (" WHERE " + " AND ".join(where)) if where else "", spec["order"])
    return conn.execute(sql).fetchall()                      # table / order come from the constant MODULES


def get_row(conn: sqlite3.Connection, module: str, row_id: int) -> Optional[sqlite3.Row]:
    spec = MODULES[module]
    where = " AND " + spec["where"] if spec.get("where") else ""
    return conn.execute("SELECT * FROM %s WHERE id = ?%s" % (spec["table"], where), (row_id,)).fetchone()


def save_row(conn: sqlite3.Connection, module: str, row_id: Optional[int], values: Dict[str, Any]) -> int:
    spec, now = MODULES[module], utc_now()
    names = [f[0] for f in spec["fields"]]
    with transaction(conn):
        if row_id is None:
            cols = names + (["kind"] if spec.get("kind") else []) + ["created_at", "updated_at"]
            args = [values[n] for n in names] + ([spec["kind"]] if spec.get("kind") else []) + [now, now]
            return conn.execute("INSERT INTO %s(%s) VALUES (%s)" % (spec["table"], ",".join(cols), ",".join("?" * len(cols))),
                                args).lastrowid
        if get_row(conn, module, row_id) is None:
            raise ModuleError(["unknown record"])
        conn.execute("UPDATE %s SET %s, updated_at = ? WHERE id = ?" % (spec["table"], ", ".join(n + " = ?" for n in names)),
                     [values[n] for n in names] + [now, row_id])
        return row_id


def delete_row(conn: sqlite3.Connection, module: str, row_id: int) -> None:
    if get_row(conn, module, row_id) is None:
        raise ModuleError(["unknown record"])
    conn.execute("DELETE FROM %s WHERE id = ?" % MODULES[module]["table"], (row_id,))


# ---------------------------------------------------------------- public views

def pick(row: Any, name: str, lang: str) -> str:
    """The text of a bilingual column (name_tr / name_en) in a language, falling back to the other one."""
    value = row[name + "_" + lang] if lang in ("tr", "en") else ""
    return value or row[name + ("_en" if lang == "tr" else "_tr")]


def upcoming(conn: sqlite3.Connection, module: str, today: Optional[str] = None, limit: int = 5) -> List[sqlite3.Row]:
    today = today or date.today().isoformat()
    return [r for r in list_rows(conn, module, True) if (r["ends_on"] or r["starts_on"]) >= today][:limit]


def search_faq(conn: sqlite3.Connection, query: str = "", lang: str = "tr") -> List[sqlite3.Row]:
    rows = list_rows(conn, "faq", True)
    words = [w for w in re.split(r"\s+", query.lower().strip()) if w][:6]
    if not words:
        return rows
    def haystack(r: sqlite3.Row) -> str:
        return " ".join((r["question_tr"], r["question_en"], r["answer_tr"], r["answer_en"], r["topic"])).lower()
    return [r for r in rows if all(w in haystack(r) for w in words)]


def live_note(conn: sqlite3.Connection, tag: Optional[str], lang: str) -> str:
    """Extra lines appended to the chatbot answer of the service intents (empty text for other intents)."""
    tr = lang == "tr"
    if tag == "announcements":
        rows = [r for r in list_rows(conn, "announcements", True)][:3]
        head = "Son duyurular:" if tr else "Latest announcements:"
        lines = ["- " + pick(r, "title", lang) for r in rows]
    elif tag in ("events_calendar", "academic_calendar"):
        rows = upcoming(conn, "events" if tag == "events_calendar" else "calendar")
        head = "Yaklaşan kayıtlar:" if tr else "Coming up:"
        lines = ["- %s: %s" % (r["starts_on"], pick(r, "title", lang)) for r in rows]
    elif tag == "faq_directory":
        count = len(list_rows(conn, "faq", True))
        head, lines = ("Sık sorulan sorular sayfasında %d kayıt var." if tr else "The FAQ page has %d entries.") % count, []
    else:
        return ""
    if not lines and tag != "faq_directory":
        return ("\n(Şu an yayında kayıt yok.)" if tr else "\n(Nothing is published right now.)")
    return "\n" + "\n".join([head] + lines)


# ---------------------------------------------------------------- tickets

def new_code() -> str:
    return "T-" + secrets.token_hex(5).upper()               # 40 random bits: the number is also the tracking secret


def create_ticket(conn: sqlite3.Connection, category: str, subject: str, message: str, contact: str, lang: str) -> str:
    subject, message, contact = subject.strip(), message.strip(), contact.strip()
    problems = []
    if not 3 <= len(subject) <= 100:
        problems.append("subject must be 3-100 characters")
    if not 10 <= len(message) <= 1500:
        problems.append("message must be 10-1500 characters")
    if len(contact) > 80:
        problems.append("contact must be at most 80 characters")
    if problems:
        raise ModuleError(problems)
    category = category if category in TICKET_CATEGORIES else "other"
    now = utc_now()
    for _ in range(5):
        code = new_code()
        try:
            conn.execute("INSERT INTO tickets(code, category, subject, message, contact, lang, created_at, updated_at) "
                         "VALUES (?,?,?,?,?,?,?,?)", (code, category, subject, message, contact,
                                                      lang if lang in ("tr", "en") else "tr", now, now))
            return code
        except sqlite3.IntegrityError:
            continue
    raise ModuleError(["could not create a ticket number, try again"])


def ticket_by_code(conn: sqlite3.Connection, code: str) -> Optional[sqlite3.Row]:
    code = code.strip().upper()
    if not re.fullmatch(r"T-[0-9A-F]{10}", code):
        return None
    return conn.execute("SELECT * FROM tickets WHERE code = ?", (code,)).fetchone()


def update_ticket(conn: sqlite3.Connection, ticket_id: int, status: str, reply: str) -> None:
    if status not in TICKET_STATUSES:
        raise ModuleError(["unknown status"])
    if len(reply) > 1000:
        raise ModuleError(["reply is longer than 1000 characters"])
    cur = conn.execute("UPDATE tickets SET status = ?, reply = ?, updated_at = ? WHERE id = ?",
                       (status, reply.strip(), utc_now(), ticket_id))
    if cur.rowcount == 0:
        raise ModuleError(["unknown ticket"])


def purge_closed_tickets(conn: sqlite3.Connection, older_than_days: int = 180) -> int:
    """Data minimisation: closed tickets older than the limit are deleted."""
    cutoff = utc_now()[:10]
    rows = conn.execute("SELECT id, updated_at FROM tickets WHERE status IN ('resolved','closed')").fetchall()
    old = [r["id"] for r in rows if (date.fromisoformat(cutoff) - date.fromisoformat(r["updated_at"][:10])).days > older_than_days]
    for tid in old:
        conn.execute("DELETE FROM tickets WHERE id = ?", (tid,))
    return len(old)


# ---------------------------------------------------------------- demo content

def seed_demo(conn: sqlite3.Connection) -> bool:
    """Fill empty tables with clearly labelled demonstration content (first start only)."""
    if conn.execute("SELECT (SELECT COUNT(*) FROM announcements) + (SELECT COUNT(*) FROM campus_events) + "
                    "(SELECT COUNT(*) FROM faq_items)").fetchone()[0]:
        return False
    today = date.today()

    def day(offset: int) -> str:                    # demo dates are relative to the first start, so they are always upcoming
        return (today + timedelta(days=offset)).isoformat()

    demo_tr, demo_en = " (Demo veri.)", " (Demo data.)"
    with transaction(conn):
        for ttr, ten, btr, ben, pin in [
            ("Hoş geldiniz" + demo_tr, "Welcome" + demo_en, "Bu duyuru örnek amaçlıdır.", "This announcement is a sample.", 1),
            ("Kütüphane çalışma saatleri" + demo_tr, "Library opening hours" + demo_en,
             "Sınav haftalarında saatler uzayabilir (örnek).", "Hours may be extended in exam weeks (sample).", 0)]:
            save_row(conn, "announcements", None, {"title_tr": ttr, "title_en": ten, "body_tr": btr, "body_en": ben,
                                                  "pinned": pin, "published": 1})
        for ttr, ten, start, end in [
            ("Ders kayıt dönemi", "Course registration period", day(14), day(20)),
            ("Ara sınav haftası", "Midterm exam week", day(60), day(67)),
            ("Yarıyıl tatili", "Winter break", day(120), day(134)),
            ("Bahar dönemi başlangıcı", "Spring term starts", day(150), "")]:
            save_row(conn, "calendar", None, {"title_tr": ttr + demo_tr, "title_en": ten + demo_en, "starts_on": start,
                                             "ends_on": end, "note_tr": "Örnek tarih.", "note_en": "Sample date.", "published": 1})
        for ttr, ten, start, place in [
            ("Kariyer günleri", "Career days", day(21), "Konferans salonu"),
            ("Kampüs konseri", "Campus concert", day(75), "Açık hava sahnesi")]:
            save_row(conn, "events", None, {"title_tr": ttr + demo_tr, "title_en": ten + demo_en, "starts_on": start, "ends_on": "",
                                           "place": place, "note_tr": "Örnek etkinlik.", "note_en": "Sample event.", "published": 1})
        for qtr, qen, atr, aen, topic in [
            ("Öğrenci belgesi nasıl alınır?", "How do I get a student certificate?", "Öğrenci İşleri'ne başvurulur (demo cevap).",
             "Apply at the Student Affairs office (demo answer).", "documents"),
            ("Wi-Fi'ye nasıl bağlanırım?", "How do I connect to Wi-Fi?", "Okul hesabınızla ağa giriş yapın (demo cevap).",
             "Sign in to the network with your school account (demo answer).", "it")]:
            save_row(conn, "faq", None, {"question_tr": qtr, "question_en": qen, "answer_tr": atr, "answer_en": aen,
                                        "topic": topic, "published": 1})
    return True
