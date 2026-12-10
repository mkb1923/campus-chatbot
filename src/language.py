"""Guessing whether a message is Turkish or English.

A simple rule-based guess, good enough for short chat messages:

    1. Turkish-only letters (ç ğ ı ö ş ü İ) -> Turkish.
    2. Otherwise count small common words from each language
       ("ne", "nerede", "mi" ... vs "what", "where", "the" ...).
    3. If there is no clear winner, keep the language used before, so
       "ok" or "123" do not switch the conversation to another language.
"""

from __future__ import annotations

from src.text_utils import tokenize

TURKISH_LETTERS = set("çğıöşüÇĞİÖŞÜ")

TURKISH_WORDS = {
    # Words are written in normalised form (no Turkish letters), because
    # they are compared with tokenize() output.
    "ne", "neler", "nerede", "nereye", "nasil", "kac", "kacta", "zaman",
    "mi", "mu", "var", "yok", "bir", "ve", "ile", "icin", "bu", "su",
    "merhaba", "selam", "tesekkur", "tesekkurler", "sagol", "evet", "hayir",
    "acik", "kapali", "saat", "nedir", "hangi", "lutfen", "yardim", "gorusuruz",
    "istiyorum", "ogrenmek", "bilgi", "kampus", "kutuphane", "yemekhane",
}

ENGLISH_WORDS = {
    "what", "where", "when", "how", "is", "are", "the", "a", "an", "do", "does",
    "can", "i", "you", "my", "to", "of", "in", "on", "open", "close", "hello",
    "hi", "thanks", "thank", "bye", "please", "help", "time", "library",
    "cafeteria", "which", "there", "about", "hours", "much", "get", "want",
    "need", "for", "with", "have", "it", "me", "from", "gym", "room", "who",
}


def detect_language(message: str, previous: str = "tr") -> str:
    """Return "tr" or "en" for this message."""
    if any(char in TURKISH_LETTERS for char in message):
        return "tr"
    words = tokenize(message)
    turkish = sum(1 for word in words if word in TURKISH_WORDS)
    english = sum(1 for word in words if word in ENGLISH_WORDS)
    if turkish > english:
        return "tr"
    if english > turkish:
        return "en"
    return previous
