"""Text helpers: Turkish-aware lower-casing, normalising and tokenising.

Why this file exists
--------------------
Users type the same question in many ways: "Kütüphane", "KÜTÜPHANE",
"kutuphane" (no Turkish keyboard), "kütüphane?!". Before we compare the
message with our patterns we turn every message into one simple form:

    "KÜTÜPHANE kaçta açılıyor?"  ->  "kutuphane kacta aciliyor"

The same function is applied to the patterns and keywords in the JSON file,
so both sides always look alike.
"""

from __future__ import annotations

import re
from typing import List

# Python's str.lower() is not correct for Turkish: "I".lower() gives "i",
# but in Turkish it should be "ı", and "İ".lower() gives "i̇" (two characters).
# So we replace these two letters ourselves before calling lower().
_TURKISH_UPPER_FIX = str.maketrans({"I": "ı", "İ": "i"})

# Turkish letters -> closest ASCII letter. This lets a user without a
# Turkish keyboard ("ogrenci isleri") match "öğrenci işleri".
_ASCII_FOLD = str.maketrans({
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "â": "a", "î": "i", "û": "u", "é": "e", "è": "e", "ê": "e",
})

# Anything that is not a letter, digit or space becomes a space.
_NON_WORD = re.compile(r"[^\w\s]")
_SPACES = re.compile(r"\s+")


def turkish_lower(text: str) -> str:
    """Lower-case a string using Turkish rules for I/İ."""
    return text.translate(_TURKISH_UPPER_FIX).lower()


def fold(text: str) -> str:
    """Lower-case and replace Turkish letters with ASCII ones.

    Punctuation is kept, so this is also safe to use on regex patterns.
    """
    return turkish_lower(text).translate(_ASCII_FOLD)


def normalize(text: str) -> str:
    """Return the simple form of a user message used for matching.

    Steps: Turkish lower-case -> ASCII fold -> remove punctuation ->
    collapse spaces.
    """
    text = fold(text)
    text = _NON_WORD.sub(" ", text)
    text = text.replace("_", " ")
    return _SPACES.sub(" ", text).strip()


def tokenize(text: str) -> List[str]:
    """Split a message into normalised words."""
    normalised = normalize(text)
    return normalised.split() if normalised else []
