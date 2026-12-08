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

Privacy: the bot never asks for names, student numbers or passwords, and only
the message text is stored. If a user still types an e-mail address or a long
number (student number, phone number), it is replaced by a placeholder before
the line is written (see ``redact``). Users are told this when the program
starts.
"""

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

FALLBACK_TAG = "fallback"

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_LONG_NUMBER = re.compile(r"\d[\d\s-]{5,}\d")   # 7+ characters of digits


def redact(text):
    """Hide e-mail addresses and long numbers before saving text."""
    text = _EMAIL.sub("[e-mail]", text)
    return _LONG_NUMBER.sub("[number]", text)


class ConversationLogger:
    def __init__(self, path, session_id):
        self.path = Path(path)
        self.session_id = session_id
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, user_message, bot_answer, intent_tag, score, language):
        entry = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "session": self.session_id,
            "language": language,
            "user": redact(user_message),
            "intent": intent_tag or FALLBACK_TAG,
            "score": score,
            "bot": bot_answer,
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_log(path):
    """Return all log entries as a list of dicts. Broken lines are skipped."""
    path = Path(path)
    if not path.exists():
        return []
    entries = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return entries


def log_statistics(entries, top=5):
    """Summarise a list of log entries.

    Returns a dict with the number of messages and sessions, the share of
    messages that got a fallback answer, the most common intents and the
    most common unanswered messages.
    """
    total = len(entries)
    intents = Counter(entry.get("intent", FALLBACK_TAG) for entry in entries)
    unanswered = Counter(
        entry.get("user", "").strip().lower()
        for entry in entries
        if entry.get("intent") == FALLBACK_TAG
    )
    return {
        "messages": total,
        "sessions": len({entry.get("session") for entry in entries}),
        "fallback_rate": (intents[FALLBACK_TAG] / total) if total else 0.0,
        "top_intents": [(tag, n) for tag, n in intents.most_common() if tag != FALLBACK_TAG][:top],
        "top_unanswered": unanswered.most_common(top),
        "languages": dict(Counter(entry.get("language") for entry in entries)),
    }
