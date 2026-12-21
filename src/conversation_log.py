"""Saving every conversation turn to a log file and reading it back.

Format: JSON Lines (one JSON object per line) in logs/conversation_log.jsonl.
We chose JSON Lines because:
    * a new line can be appended without reading the whole file,
    * a broken line (e.g. the program was killed) does not break the others,
    * each line is still easy to read for a human.

Example line:
    {"time": "2026-12-08T14:03:11", "session": "a1b2c3d4", "language": "tr",
     "user": "kütüphane kaçta açılıyor", "intent": "library_hours",
     "score": 4, "bot": "Kütüphane hafta içi 08:00-22:00 ..."}

The log is used by the --stats option to see which questions are asked most
and which ones the bot could not answer (useful to improve intents.json).

Privacy and safety
------------------
* The bot never asks for personal data. If a user types some anyway, e-mail
  addresses, links, IBANs, phone / card / student numbers, passwords and
  "my name is ..." phrases are replaced by placeholders *before* anything is
  written (see ``redact``). Redaction is also applied again when statistics
  are printed, so older log lines cannot leak through ``--stats``.
* Stored texts are cut to a maximum length and control characters are removed.
* The file is created readable only by its owner (where the OS supports it).
* The log is size-limited: when it reaches ``max_bytes`` it is rotated to
  ``conversation_log.jsonl.1`` (and ``.2`` ...), keeping ``backups`` old files.
* ``clear_log`` deletes the log and its rotated copies.
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_WRITE_LOCK = threading.Lock()   # the Flask dev server answers requests in several threads

FALLBACK_TAG = "fallback"
CLARIFY_TAG = "clarify"       # the bot asked which of two topics was meant

MAX_USER_CHARS = 500
MAX_BOT_CHARS = 2000
MAX_LINE_CHARS = 20000        # longer lines in a log file are ignored when reading
DEFAULT_MAX_BYTES = 1_000_000
DEFAULT_BACKUPS = 3
STATS_TEXT_CHARS = 60

_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?\d[A-Z0-9]{3}){3,}(?:\s?[A-Z0-9]{1,4})?\b", re.IGNORECASE)
_SECRET = re.compile(
    r"\b((?:şifre|sifre|parola|password|passcode|pin|cvv)\w*)\s*(?:is\s+|[:=]\s*)?\S+", re.IGNORECASE)
_NAME = re.compile(
    r"\b(adım|adim|ismim|ad soyad|my name is|i am called)\s*[:=]?\s+"
    r"[^\W\d_]+(?:\s+[^\W\d_]+)?", re.IGNORECASE)
_LONG_NUMBER = re.compile(r"\+?\d[\d\s().-]{4,}\d")   # 6+ characters of digits
_SHORT_ID = re.compile(r"(?<![\d:.,])\d{5}(?![\d:.,])")  # 5-digit numbers (not times)


def clean_text(text: Any, limit: int) -> str:
    """Make any value a safe, single-purpose string: no control characters, cut to ``limit``."""
    text = _CONTROL.sub(" ", str(text))
    return text[:limit]


def redact(text: str) -> str:
    """Hide e-mail addresses, links, IBANs, secrets, names and long numbers."""
    text = _EMAIL.sub("[e-mail]", text)
    text = _URL.sub("[link]", text)
    text = _SECRET.sub(lambda m: m.group(1) + " [secret]", text)
    text = _NAME.sub(lambda m: m.group(1) + " [name]", text)
    text = _IBAN.sub("[iban]", text)
    text = _LONG_NUMBER.sub("[number]", text)
    return _SHORT_ID.sub("[number]", text)


def _backup_path(path: Path, index: int) -> Path:
    return path.with_name(path.name + "." + str(index))


class ConversationLogger:
    def __init__(self, path, session_id: str, max_bytes: int = DEFAULT_MAX_BYTES,
                 backups: int = DEFAULT_BACKUPS) -> None:
        self.path = Path(path)
        self.session_id = session_id
        self.max_bytes = max_bytes
        self.backups = max(0, backups)
        self.failed = False
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _rotate(self) -> None:
        """Move the log to ``.1`` (shifting older copies); drop the oldest."""
        if self.backups == 0:
            self.path.unlink()
            return
        oldest = _backup_path(self.path, self.backups)
        if oldest.exists():
            oldest.unlink()
        for index in range(self.backups - 1, 0, -1):
            source = _backup_path(self.path, index)
            if source.exists():
                source.replace(_backup_path(self.path, index + 1))
        self.path.replace(_backup_path(self.path, 1))

    def log(self, user_message: str, bot_answer: str, intent_tag: Optional[str],
            score: float, language: str) -> None:
        """Append one turn. A broken log must never break the chat, so errors are reported once."""
        entry = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "session": self.session_id,
            "language": language,
            "user": redact(clean_text(user_message, MAX_USER_CHARS)),
            "intent": intent_tag or FALLBACK_TAG,
            "score": score,
            "bot": clean_text(bot_answer, MAX_BOT_CHARS),
        }
        line = json.dumps(entry, ensure_ascii=False) + "\n"
        try:
            with _WRITE_LOCK:
                if self.path.exists() and self.path.stat().st_size >= self.max_bytes:
                    self._rotate()
                descriptor = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                with os.fdopen(descriptor, "a", encoding="utf-8") as handle:
                    handle.write(line)
        except OSError as error:
            if not self.failed:
                self.failed = True
                print("Warning: conversation log disabled (" + str(error.strerror) + ")", file=sys.stderr)


def log_files(path) -> List[Path]:
    """The log file followed by its rotated copies that exist (newest first)."""
    path = Path(path)
    files = [path] if path.exists() else []
    index = 1
    while _backup_path(path, index).exists():
        files.append(_backup_path(path, index))
        index += 1
    return files


def read_log(path, include_backups: bool = False, limit: int = 50000) -> List[Dict[str, Any]]:
    """Return log entries (oldest first) as a list of dicts.

    Broken lines, lines that are not JSON objects, over-long lines and bad
    UTF-8 are skipped instead of raising. At most ``limit`` newest entries are kept.
    """
    path = Path(path)
    files = log_files(path) if include_backups else ([path] if path.exists() else [])
    entries: List[Dict[str, Any]] = []
    for file in reversed(files):                       # oldest file first
        try:
            with file.open(encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    line = line.strip()
                    if not line or len(line) > MAX_LINE_CHARS:
                        continue
                    try:
                        entry = json.loads(line)
                    except (json.JSONDecodeError, RecursionError):
                        continue
                    if isinstance(entry, dict):
                        entries.append(entry)
        except OSError:
            continue
    return entries[-limit:]


def clear_log(path) -> int:
    """Delete the log file and its rotated copies. Returns how many files were removed."""
    removed = 0
    for file in log_files(path):
        try:
            file.unlink()
            removed += 1
        except OSError:
            pass
    return removed


def _text(entry: Dict[str, Any], key: str) -> str:
    value = entry.get(key)
    return value if isinstance(value, str) else ""


def log_statistics(entries: List[Dict[str, Any]], top: int = 5) -> Dict[str, Any]:
    """Summarise a list of log entries.

    Returns a dict with the number of messages and sessions, the share of
    messages that got a fallback answer, the most common intents and the
    most common unanswered messages. Texts are redacted again and shortened
    so the statistics never show private data.
    """
    total = len(entries)
    tags = [_text(entry, "intent") or FALLBACK_TAG for entry in entries]
    intents = Counter(tags)
    unanswered: Counter = Counter(
        redact(clean_text(_text(entry, "user"), STATS_TEXT_CHARS * 4)).strip().lower()[:STATS_TEXT_CHARS]
        for entry, tag in zip(entries, tags)
        if tag == FALLBACK_TAG and _text(entry, "user").strip()
    )
    top_intents: List[Tuple[str, int]] = [
        (tag, n) for tag, n in intents.most_common() if tag not in (FALLBACK_TAG, CLARIFY_TAG)][:top]
    return {
        "messages": total,
        "sessions": len({_text(entry, "session") for entry in entries}),
        "fallback_rate": (intents[FALLBACK_TAG] / total) if total else 0.0,
        "top_intents": top_intents,
        "top_unanswered": unanswered.most_common(top),
        "languages": dict(Counter(_text(entry, "language") or "?" for entry in entries)),
    }
