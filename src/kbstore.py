"""The knowledge base inside SQLite: import, export, editing and publishing.

The JSON file ``data/intents.json`` stays the interchange format. This module
converts between it and the tables of ``src/db.py``:

    JSON file --import_data--> SQLite --export_data--> dict (same format)
                                  |
                           load_knowledge_db --> KnowledgeBase (used by the Chatbot)

Every change goes through ``publish`` (or ``preview``): the change is applied
inside a transaction, the resulting knowledge base is built and validated, and
only a valid result is committed. An invalid change is rolled back, so the
live chatbot can never end up with a broken knowledge base.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from src.db import get_meta, set_meta, transaction, utc_now
from src.knowledge import DEFAULT_SETTINGS, LANGUAGES, KnowledgeBase, build_knowledge
from src.validate import validate_knowledge

TAG_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")
MAX_ITEMS = 60            # patterns, keywords, examples, answers per intent and language
MAX_FOLLOWUPS = 12
MAX_TEXT = 1500
MAX_PATTERN = 300
SETTING_KEYS = ("default_language", "min_score", "fallbacks_before_help", "typo_tolerance")


class KnowledgeError(ValueError):
    """The change would make the knowledge base invalid; ``problems`` lists why."""

    def __init__(self, problems: List[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


# ---------------------------------------------------------------- export / load

def _load_synonyms(conn: sqlite3.Connection) -> List[Any]:
    """Synonym groups are stored as one JSON text in the meta table (validated by build_knowledge)."""
    try:
        value = json.loads(get_meta(conn, "synonyms", "[]"))
    except ValueError:
        return []
    return value if isinstance(value, list) else []


def export_data(conn: sqlite3.Connection, include_disabled: bool = True) -> Dict[str, Any]:
    """The whole knowledge base as a dictionary in the intents.json format."""
    q = conn.execute
    settings = dict(DEFAULT_SETTINGS)
    settings["default_language"] = get_meta(conn, "default_language", "tr")
    settings["min_score"] = int(get_meta(conn, "min_score", "1"))
    settings["fallbacks_before_help"] = int(get_meta(conn, "fallbacks_before_help", "2"))
    settings["typo_tolerance"] = get_meta(conn, "typo_tolerance", "1") == "1"
    data: Dict[str, Any] = {
        "bot_name": get_meta(conn, "bot_name", "CampusBot"),
        "demo_data": get_meta(conn, "demo_data", "0") == "1",
        "_note": get_meta(conn, "note", ""),
        "settings": settings,
        "synonyms": _load_synonyms(conn),
        "categories": [{"slug": r["slug"], "title": {"tr": r["title_tr"], "en": r["title_en"]}, "icon": r["icon"]}
                       for r in q("SELECT * FROM categories ORDER BY position, id")],
        "fallback": {lang: [r["text"] for r in q(
            "SELECT text FROM kb_texts WHERE kind='fallback' AND lang=? ORDER BY position, id", (lang,))]
            for lang in LANGUAGES},
        "help_hint": {lang: (q("SELECT text FROM kb_texts WHERE kind='help_hint' AND lang=? "
                               "ORDER BY position, id LIMIT 1", (lang,)).fetchone() or {"text": ""})["text"]
                      for lang in LANGUAGES},
        "intents": [],
    }
    cats = {r["id"]: r["slug"] for r in q("SELECT id, slug FROM categories")}
    where = "" if include_disabled else "WHERE enabled = 1"
    for row in q("SELECT * FROM intents %s ORDER BY position, id" % where).fetchall():   # fixed text only
        iid = row["id"]
        intent: Dict[str, Any] = {
            "tag": row["tag"],
            "title": {"tr": row["title_tr"], "en": row["title_en"]},
            "patterns": _col(conn, "intent_patterns", "pattern", iid),
            "keywords": _col(conn, "intent_keywords", "keyword", iid),
            "responses": {lang: _col(conn, "intent_responses", "text", iid, lang) for lang in LANGUAGES},
            "examples": {lang: _col(conn, "intent_examples", "text", iid, lang) for lang in LANGUAGES},
            "followups": [],
        }
        if row["category_id"] in cats:
            intent["category"] = cats[row["category_id"]]
        if not row["enabled"]:
            intent["enabled"] = False
        for fu in q("SELECT * FROM followups WHERE intent_id=? ORDER BY position, id", (iid,)).fetchall():
            intent["followups"].append({
                "label": {"tr": fu["label_tr"], "en": fu["label_en"]},
                "patterns": [r["pattern"] for r in q(
                    "SELECT pattern FROM followup_patterns WHERE followup_id=? ORDER BY position, id", (fu["id"],))],
                "responses": {lang: [r["text"] for r in q(
                    "SELECT text FROM followup_responses WHERE followup_id=? AND lang=? ORDER BY position, id",
                    (fu["id"], lang))] for lang in LANGUAGES},
            })
        data["intents"].append(intent)
    return data


def _col(conn: sqlite3.Connection, table: str, column: str, intent_id: int, lang: Optional[str] = None) -> List[str]:
    # table / column are fixed strings from this module, never user input
    if lang is None:
        rows = conn.execute("SELECT %s FROM %s WHERE intent_id=? ORDER BY position, id" % (column, table), (intent_id,))
    else:
        rows = conn.execute("SELECT %s FROM %s WHERE intent_id=? AND lang=? ORDER BY position, id" % (column, table),
                            (intent_id, lang))
    return [r[0] for r in rows]


def load_knowledge_db(conn: sqlite3.Connection) -> KnowledgeBase:
    """Build the KnowledgeBase the chatbot uses (disabled intents are left out)."""
    return build_knowledge(export_data(conn, include_disabled=False))


def kb_version(conn: sqlite3.Connection) -> int:
    return int(get_meta(conn, "kb_version", "0"))


# ---------------------------------------------------------------- import

_KB_TABLES = ("followup_responses", "followup_patterns", "followups", "intent_examples", "intent_responses",
              "intent_keywords", "intent_patterns", "intents", "categories", "kb_texts")


def import_data(conn: sqlite3.Connection, data: Any, replace: bool = True, who: str = "system",
                summary: str = "import") -> Dict[str, int]:
    """Validate ``data`` (intents.json format) and store it, replacing the current knowledge base.

    Raises ``KnowledgeError`` (nothing is changed) when the data is invalid.
    """
    problems, _warnings, _kb = check_data(data)
    if problems:
        raise KnowledgeError(problems)
    with transaction(conn):
        _write_all(conn, data)
        bump_version(conn)
        record_version(conn, who, summary)
    return {"intents": len(data["intents"]), "categories": len(data.get("categories", []))}


def _write_all(conn: sqlite3.Connection, data: Dict[str, Any]) -> None:
    for table in _KB_TABLES:
        conn.execute("DELETE FROM %s" % table)             # fixed table names
    settings = dict(DEFAULT_SETTINGS)
    settings.update(data.get("settings", {}))
    set_meta(conn, "bot_name", str(data.get("bot_name", "CampusBot")))
    set_meta(conn, "demo_data", "1" if data.get("demo_data") else "0")
    set_meta(conn, "note", str(data.get("_note", "")))
    set_meta(conn, "synonyms", json.dumps(data.get("synonyms", []), ensure_ascii=False))
    set_meta(conn, "default_language", settings["default_language"])
    set_meta(conn, "min_score", str(int(settings["min_score"])))
    set_meta(conn, "fallbacks_before_help", str(int(settings["fallbacks_before_help"])))
    set_meta(conn, "typo_tolerance", "1" if settings["typo_tolerance"] else "0")
    for position, cat in enumerate(data.get("categories", [])):
        conn.execute("INSERT INTO categories(slug, title_tr, title_en, icon, position) VALUES (?,?,?,?,?)",
                     (cat["slug"], cat["title"]["tr"], cat["title"]["en"], cat.get("icon", "info"), position))
    for lang in LANGUAGES:
        for position, text in enumerate(data["fallback"][lang]):
            conn.execute("INSERT INTO kb_texts(kind, lang, text, position) VALUES ('fallback',?,?,?)",
                         (lang, text, position))
        conn.execute("INSERT INTO kb_texts(kind, lang, text, position) VALUES ('help_hint',?,?,0)",
                     (lang, data["help_hint"][lang]))
    for position, intent in enumerate(data["intents"]):
        _insert_intent(conn, intent, position)


def _insert_intent(conn: sqlite3.Connection, intent: Dict[str, Any], position: int) -> int:
    cat = intent.get("category")
    cat_row = conn.execute("SELECT id FROM categories WHERE slug = ?", (cat,)).fetchone() if cat else None
    cur = conn.execute(
        "INSERT INTO intents(tag, category_id, title_tr, title_en, enabled, position, updated_at) VALUES (?,?,?,?,?,?,?)",
        (intent["tag"], cat_row["id"] if cat_row else None, intent["title"]["tr"], intent["title"]["en"],
         0 if intent.get("enabled") is False else 1, position, utc_now()))
    iid = cur.lastrowid
    _write_children(conn, iid, intent)
    return iid


def _write_children(conn: sqlite3.Connection, iid: int, intent: Dict[str, Any]) -> None:
    for table, column, values in (("intent_patterns", "pattern", intent.get("patterns", [])),
                                  ("intent_keywords", "keyword", intent.get("keywords", []))):
        for position, value in enumerate(values):
            conn.execute("INSERT INTO %s(intent_id, %s, position) VALUES (?,?,?)" % (table, column),
                         (iid, value, position))
    for table, source in (("intent_responses", intent["responses"]), ("intent_examples", intent.get("examples", {}))):
        for lang in LANGUAGES:
            for position, text in enumerate(source.get(lang, [])):
                conn.execute("INSERT INTO %s(intent_id, lang, text, position) VALUES (?,?,?,?)" % table,
                             (iid, lang, text, position))
    for position, fu in enumerate(intent.get("followups", [])):
        label = fu.get("label", {})
        cur = conn.execute("INSERT INTO followups(intent_id, label_tr, label_en, position) VALUES (?,?,?,?)",
                           (iid, label.get("tr", ""), label.get("en", ""), position))
        for p, pattern in enumerate(fu["patterns"]):
            conn.execute("INSERT INTO followup_patterns(followup_id, pattern, position) VALUES (?,?,?)",
                         (cur.lastrowid, pattern, p))
        for lang in LANGUAGES:
            for p, text in enumerate(fu["responses"].get(lang, [])):
                conn.execute("INSERT INTO followup_responses(followup_id, lang, text, position) VALUES (?,?,?,?)",
                             (cur.lastrowid, lang, text, p))


def seed_from_json(conn: sqlite3.Connection, path: Union[str, Path]) -> bool:
    """First start: load the JSON knowledge base into an empty database. Returns True if it did."""
    if conn.execute("SELECT COUNT(*) FROM intents").fetchone()[0]:
        return False
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    import_data(conn, data)
    return True


# ---------------------------------------------------------------- checking and publishing

def check_data(data: Any) -> Tuple[List[str], List[str], Optional[KnowledgeBase]]:
    """Validate a knowledge dictionary: (errors, warnings, KnowledgeBase or None).

    Patterns that are very slow on long text are treated as errors here, because an
    administrator could otherwise slow the server down with one expression.
    """
    try:
        kb = build_knowledge(data)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        return [str(error)], [], None
    errors, warnings = validate_knowledge(kb)
    slow = [w for w in warnings if "is slow on long input" in w]
    errors = errors + slow
    warnings = [w for w in warnings if w not in slow]
    return errors, warnings, kb


def check_db(conn: sqlite3.Connection) -> Tuple[List[str], List[str], Optional[KnowledgeBase]]:
    return check_data(export_data(conn))


def publish(conn: sqlite3.Connection, change: Callable[[sqlite3.Connection], Any], who: str = "",
            summary: str = "") -> Tuple[Any, List[str]]:
    """Apply ``change`` and commit only if the knowledge base stays valid.

    Every successful publish also stores a snapshot in ``kb_versions`` (same transaction), so the
    history can be compared and rolled back. Returns (result of change, warnings). Raises
    KnowledgeError after a rollback.
    """
    with transaction(conn) as tx:
        result = change(tx)
        errors, warnings, _kb = check_db(tx)
        if errors:
            raise KnowledgeError(errors)
        bump_version(tx)
        record_version(tx, who, summary)
    return result, warnings


# ---------------------------------------------------------------- history, comparison, rollback

MAX_VERSIONS = 40


def record_version(conn: sqlite3.Connection, who: str = "", summary: str = "") -> int:
    """Store a snapshot of the whole knowledge base (the newest MAX_VERSIONS are kept)."""
    with transaction(conn):
        vid = conn.execute(
            "INSERT INTO kb_versions(kb_version, created_at, username, summary, data) VALUES (?,?,?,?,?)",
            (kb_version(conn), utc_now(), who[:64], summary[:200], json.dumps(export_data(conn), ensure_ascii=False))).lastrowid
        conn.execute("DELETE FROM kb_versions WHERE id NOT IN (SELECT id FROM kb_versions ORDER BY id DESC LIMIT ?)",
                     (MAX_VERSIONS,))
    return vid


def list_versions(conn: sqlite3.Connection) -> List[sqlite3.Row]:
    return conn.execute("SELECT id, kb_version, created_at, username, summary, length(data) AS size "
                        "FROM kb_versions ORDER BY id DESC").fetchall()


def get_version(conn: sqlite3.Connection, version_id: int) -> Optional[Dict[str, Any]]:
    row = conn.execute("SELECT * FROM kb_versions WHERE id = ?", (version_id,)).fetchone()
    if row is None:
        return None
    return {"id": row["id"], "kb_version": row["kb_version"], "created_at": row["created_at"], "username": row["username"],
            "summary": row["summary"], "data": json.loads(row["data"])}


_INTENT_FIELDS = ("category", "enabled", "title", "patterns", "keywords", "responses", "examples", "followups")


def diff_data(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    """Compare two knowledge dictionaries: added / removed / changed intents (with the changed fields)."""
    a = {i["tag"]: i for i in old.get("intents", [])}
    b = {i["tag"]: i for i in new.get("intents", [])}
    changed = []
    for tag in sorted(set(a) & set(b)):
        fields = [f for f in _INTENT_FIELDS if a[tag].get(f) != b[tag].get(f)]
        if fields:
            changed.append({"tag": tag, "fields": fields})
    other = [k for k in ("settings", "synonyms", "fallback", "help_hint", "categories", "bot_name") if old.get(k) != new.get(k)]
    return {"added": sorted(set(b) - set(a)), "removed": sorted(set(a) - set(b)), "changed": changed, "other": other}


def rollback_to(conn: sqlite3.Connection, version_id: int, who: str = "") -> int:
    """Restore the knowledge base of an earlier snapshot. This itself is a new version (history is never rewritten)."""
    snap = get_version(conn, version_id)
    if snap is None:
        raise KnowledgeError(["unknown version"])
    problems, _w, _kb = check_data(snap["data"])
    if problems:
        raise KnowledgeError(problems)
    publish(conn, lambda c: _write_all(c, snap["data"]), who, "rollback to version #%d" % version_id)
    return snap["id"]


class _Rollback(Exception):
    pass


def preview(conn: sqlite3.Connection, change: Callable[[sqlite3.Connection], Any]) -> Tuple[List[str], List[str], Optional[KnowledgeBase]]:
    """Apply ``change`` only to look at the result, then roll it back.

    Returns (errors, warnings, KnowledgeBase). The returned KnowledgeBase is a
    standalone object, so it can be used to answer a test question afterwards.
    """
    outcome: Tuple[List[str], List[str], Optional[KnowledgeBase]] = ([], [], None)
    try:
        with transaction(conn) as tx:
            change(tx)
            outcome = check_db(tx)
            raise _Rollback()
    except _Rollback:
        pass
    return outcome


def bump_version(conn: sqlite3.Connection) -> int:
    version = kb_version(conn) + 1
    set_meta(conn, "kb_version", str(version))
    return version


# ---------------------------------------------------------------- admin edits

def _clean_list(values: Any, what: str, limit: int = MAX_TEXT) -> List[str]:
    if not isinstance(values, list):
        raise KnowledgeError([what + " must be a list"])
    result = []
    for value in values:
        text = str(value).replace("\r\n", "\n").strip()
        if not text:
            continue
        if len(text) > limit:
            raise KnowledgeError(["%s: an entry is longer than %d characters" % (what, limit)])
        result.append(text)
    if len(result) > MAX_ITEMS:
        raise KnowledgeError(["%s: more than %d entries" % (what, MAX_ITEMS)])
    return result


def clean_intent(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalise and size-check an intent coming from a form or an API. Raises KnowledgeError."""
    tag = str(raw.get("tag", "")).strip()
    if not TAG_RE.match(tag):
        raise KnowledgeError(["tag must be 2-40 characters: lowercase letters, digits and _, starting with a letter"])
    title = {lang: str(raw.get("title", {}).get(lang, "")).strip() for lang in LANGUAGES}
    for lang in LANGUAGES:
        if not title[lang] or len(title[lang]) > 100:
            raise KnowledgeError(["title (%s) is required and at most 100 characters" % lang])
    out: Dict[str, Any] = {
        "tag": tag, "title": title, "category": (raw.get("category") or None),
        "enabled": bool(raw.get("enabled", True)),
        "patterns": _clean_list(raw.get("patterns", []), "patterns", MAX_PATTERN),
        "keywords": _clean_list(raw.get("keywords", []), "keywords", 80),
        "responses": {lang: _clean_list(raw.get("responses", {}).get(lang, []), "answers (%s)" % lang)
                      for lang in LANGUAGES},
        "examples": {lang: _clean_list(raw.get("examples", {}).get(lang, []), "examples (%s)" % lang, 200)
                     for lang in LANGUAGES},
        "followups": [],
    }
    followups = raw.get("followups", [])
    if not isinstance(followups, list) or len(followups) > MAX_FOLLOWUPS:
        raise KnowledgeError(["at most %d follow-ups" % MAX_FOLLOWUPS])
    for fu in followups:
        entry = {
            "label": {lang: str(fu.get("label", {}).get(lang, "")).strip()[:60] for lang in LANGUAGES},
            "patterns": _clean_list(fu.get("patterns", []), "follow-up patterns", MAX_PATTERN),
            "responses": {lang: _clean_list(fu.get("responses", {}).get(lang, []), "follow-up answers (%s)" % lang)
                          for lang in LANGUAGES},
        }
        if entry["patterns"] or any(entry["responses"].values()):          # fully empty slots are ignored
            out["followups"].append(entry)
    return out


def save_intent(conn: sqlite3.Connection, intent_id: Optional[int], raw: Dict[str, Any]) -> int:
    """Create (``intent_id`` None) or replace an intent. Call inside ``publish`` / ``preview``."""
    intent = clean_intent(raw)
    clash = conn.execute("SELECT id FROM intents WHERE tag = ? AND id IS NOT ?", (intent["tag"], intent_id)).fetchone()
    if clash:
        raise KnowledgeError(["an intent with the tag '%s' already exists" % intent["tag"]])
    if intent["category"] and not conn.execute("SELECT 1 FROM categories WHERE slug = ?", (intent["category"],)).fetchone():
        raise KnowledgeError(["unknown category"])
    if intent_id is None:
        position = conn.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM intents").fetchone()[0]
        return _insert_intent(conn, intent, position)
    row = conn.execute("SELECT id, position FROM intents WHERE id = ?", (intent_id,)).fetchone()
    if row is None:
        raise KnowledgeError(["intent not found"])
    for table in ("intent_patterns", "intent_keywords", "intent_responses", "intent_examples", "followups"):
        conn.execute("DELETE FROM %s WHERE intent_id = ?" % table, (intent_id,))          # fixed table names
    cat = conn.execute("SELECT id FROM categories WHERE slug = ?", (intent["category"],)).fetchone() if intent["category"] else None
    conn.execute("UPDATE intents SET tag=?, category_id=?, title_tr=?, title_en=?, enabled=?, updated_at=? WHERE id=?",
                 (intent["tag"], cat["id"] if cat else None, intent["title"]["tr"], intent["title"]["en"],
                  1 if intent["enabled"] else 0, utc_now(), intent_id))
    _write_children(conn, intent_id, intent)
    return intent_id


def delete_intent(conn: sqlite3.Connection, intent_id: int) -> None:
    if conn.execute("DELETE FROM intents WHERE id = ?", (intent_id,)).rowcount == 0:
        raise KnowledgeError(["intent not found"])


def save_category(conn: sqlite3.Connection, category_id: Optional[int], slug: str, title_tr: str, title_en: str,
                  icon: str) -> int:
    slug, title_tr, title_en, icon = slug.strip(), title_tr.strip(), title_en.strip(), icon.strip() or "info"
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", slug):
        raise KnowledgeError(["slug: lowercase letters, digits, - or _ (max 40)"])
    if not (title_tr and title_en) or max(len(title_tr), len(title_en)) > 80:
        raise KnowledgeError(["both titles are required (max 80 characters)"])
    if not re.fullmatch(r"[a-z0-9-]{1,30}", icon):
        raise KnowledgeError(["icon name: lowercase letters, digits and -"])
    clash = conn.execute("SELECT id FROM categories WHERE slug = ? AND id IS NOT ?", (slug, category_id)).fetchone()
    if clash:
        raise KnowledgeError(["a category with this slug already exists"])
    if category_id is None:
        position = conn.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM categories").fetchone()[0]
        return conn.execute("INSERT INTO categories(slug, title_tr, title_en, icon, position) VALUES (?,?,?,?,?)",
                            (slug, title_tr, title_en, icon, position)).lastrowid
    if conn.execute("UPDATE categories SET slug=?, title_tr=?, title_en=?, icon=? WHERE id=?",
                    (slug, title_tr, title_en, icon, category_id)).rowcount == 0:
        raise KnowledgeError(["category not found"])
    return category_id


def delete_category(conn: sqlite3.Connection, category_id: int) -> None:
    """Intents of the category stay and become uncategorised (ON DELETE SET NULL)."""
    if conn.execute("DELETE FROM categories WHERE id = ?", (category_id,)).rowcount == 0:
        raise KnowledgeError(["category not found"])


def save_settings(conn: sqlite3.Connection, values: Dict[str, Any]) -> None:
    default_language = str(values.get("default_language", "tr"))
    if default_language not in LANGUAGES:
        raise KnowledgeError(["default language must be tr or en"])
    try:
        min_score = int(values.get("min_score", 1))
        before_help = int(values.get("fallbacks_before_help", 2))
    except (TypeError, ValueError):
        raise KnowledgeError(["min score and fallbacks-before-help must be whole numbers"])
    if not (1 <= min_score <= 10 and 1 <= before_help <= 10):
        raise KnowledgeError(["min score and fallbacks-before-help must be between 1 and 10"])
    name = str(values.get("bot_name", "")).strip()
    if not name or len(name) > 40:
        raise KnowledgeError(["bot name is required (max 40 characters)"])
    set_meta(conn, "bot_name", name)
    set_meta(conn, "default_language", default_language)
    set_meta(conn, "min_score", str(min_score))
    set_meta(conn, "fallbacks_before_help", str(before_help))
    set_meta(conn, "typo_tolerance", "1" if values.get("typo_tolerance") else "0")
    set_meta(conn, "demo_data", "1" if values.get("demo_data") else "0")


def save_fallbacks(conn: sqlite3.Connection, fallback: Dict[str, List[str]], help_hint: Dict[str, str]) -> None:
    conn.execute("DELETE FROM kb_texts")
    for lang in LANGUAGES:
        answers = _clean_list(fallback.get(lang, []), "fallback answers (%s)" % lang)
        hint = str(help_hint.get(lang, "")).strip()
        if not answers or not hint:
            raise KnowledgeError(["fallback answers and the help text are required in both languages"])
        for position, text in enumerate(answers):
            conn.execute("INSERT INTO kb_texts(kind, lang, text, position) VALUES ('fallback',?,?,?)", (lang, text, position))
        conn.execute("INSERT INTO kb_texts(kind, lang, text, position) VALUES ('help_hint',?,?,0)", (lang, hint[:MAX_TEXT]))
