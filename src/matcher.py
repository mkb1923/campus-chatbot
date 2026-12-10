"""Finding the intent that best fits a user message.

How the score works
-------------------
For every intent we count points:

    * a regular expression pattern matches the message  -> +3 points
      (only counted once per intent, even if several patterns match)
    * each keyword found in the message                  -> +1 point

The intent with the most points wins. If no intent reaches ``min_score``
the bot does not understand the message and gives a fallback answer.

Why regex is worth more than a keyword: a pattern like
``kütüphane.*(saat|açık)`` describes a whole question, while one keyword
("kütüphane") only shows the topic.

Turkish adds suffixes to words: "kütüphane", "kütüphanede", "kütüphanenin".
So a keyword of 4+ letters also matches a word that *starts* with it.

Typo tolerance
--------------
Before scoring, words the bot does not know are compared with the words used
in the knowledge base. A word of 5+ letters that is one (or, for long words,
two) edits away from a known word is replaced by it, so "kütüpane kaçta
açılıyor" still finds the library. The message is scored both as typed and
corrected, and the better score is used.

Confidence
----------
``MatchResult.confidence_score`` (0..1) is calibrated from the score, the lead
over the second best topic, the *coverage* (how many words of the message the
topic explains) and whether typo correction was needed. The label is "high"
(strong and clear), "medium", "low" or "none". A long message of which only one
word matches therefore never gets a high confidence. Two topics with the same
score are reported as ``ambiguous``.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, List, Optional, Sequence

from src.text_utils import normalize

PATTERN_POINTS = 3
KEYWORD_POINTS = 1
MIN_PREFIX_LENGTH = 4   # shorter keywords must match the whole word
MIN_TYPO_LENGTH = 4     # shorter words are never "corrected"
UNKNOWN_LIMIT = 0.5      # keyword-only match where this share of the content words is unknown -> "not understood"
HIGH_CONFIDENCE = 0.80
# Words that carry no topic information; they are ignored when measuring coverage.
STOPWORDS = frozenset([
    "bir", "ve", "ile", "icin", "ama", "mi", "mu", "mı", "bu", "su", "var", "yok", "the", "and", "for", "are",
    "was", "what", "where", "when", "how", "does", "can", "please", "lutfen", "about", "hakkinda", "nedir",
    "neler", "nasil", "nerede", "ne", "kac", "hangi", "kim", "kimi", "kime", "kadar", "miyim", "misin", "musun", "miyiz",
    "olur", "olabilir", "gibi", "istiyorum", "istiyor", "gerek", "gerekli", "lazim", "yapmali", "yapmaliyim", "nereye",
    "nereden", "zaman", "ben", "bana", "benim", "var", "mıyım", "mıdır", "midir", "does", "did", "have", "has", "you",
    "your", "with", "from", "that", "this", "there", "would", "could", "should", "need", "want", "tell", "show", "know",
    "get", "who", "which", "will", "why", "any", "some", "also", "ever",
])
MEDIUM_CONFIDENCE = 0.55


@dataclass
class MatchResult:
    intent: Any                    # the Intent, or None when nothing matched
    score: int
    runner_up: Any = None          # second best Intent (or None)
    runner_score: int = 0
    corrected: bool = False        # True if the match needed typo correction
    text: str = ""                 # the normalised (and maybe corrected) message
    coverage: float = 1.0          # share of the message's words explained by the best topic
    confidence_score: float = 0.0  # calibrated 0..1

    @property
    def ambiguous(self) -> bool:
        """Two different intents have the same, best score."""
        return self.intent is not None and self.runner_up is not None and self.runner_score == self.score

    @property
    def confidence(self) -> str:
        if self.intent is None:
            return "none"
        if self.confidence_score >= HIGH_CONFIDENCE and self.score > PATTERN_POINTS:
            return "high"
        if self.confidence_score >= MEDIUM_CONFIDENCE:
            return "medium"
        return "low"


def edit_distance(a: str, b: str, limit: int) -> int:
    """Damerau-Levenshtein distance (swaps count 1); returns limit+1 if above ``limit``."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    previous, before = list(range(len(b) + 1)), None
    for i in range(1, len(a) + 1):
        row = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            row[j] = min(previous[j] + 1, row[j - 1] + 1, previous[j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                row[j] = min(row[j], before[j - 2] + 1)
        if min(row) > limit:
            return limit + 1
        previous, before = row, previous
    return previous[-1]


def correct_word(word: str, vocabulary: Sequence[str]) -> str:
    """Return the known word that ``word`` is a typo of, or ``word`` itself."""
    if len(word) < MIN_TYPO_LENGTH or not word.isalpha() or word in vocabulary or word in STOPWORDS:
        return word
    if any(len(known) >= 6 and word.startswith(known) for known in vocabulary):  # normal suffixed form
        return word
    limit = 1 if len(word) <= 7 else 2
    if len(word) == 4 and not any(known[0] == word[0] and known != word and (
            sorted(known) == sorted(word) or (len(known) != 4 and edit_distance(word, known, 1) == 1)) for known in vocabulary):
        # four-letter words: only a swap ("prak" -> "park") or a missing/extra letter, never a substitution ("lose" -> "lost")
        return word
    best, best_distance = word, limit + 1
    for known in vocabulary:
        if known[0] != word[0]:
            continue
        distance = edit_distance(word, known, limit)
        if len(known) >= 7 and len(word) > len(known):          # typo + Turkish suffix
            distance = min(distance, 1 + edit_distance(word[:len(known)], known, limit))
        if distance < best_distance:
            best, best_distance = known, distance
    return best


def correct_typos(words: List[str], vocabulary: Sequence[str]) -> List[str]:
    return [correct_word(word, vocabulary) for word in words]


_SOFTEN = {"p": "b", "k": "g", "t": "d"}


def keyword_found(keyword: str, words: Sequence[str], text: str) -> bool:
    """Is this (normalised) keyword in the message?

    ``words`` is the list of words of the normalised message and ``text`` is
    the whole normalised message.
    """
    if " " in keyword:
        # Multi-word keyword such as "ogrenci isleri": look for the phrase.
        return (" " + keyword + " ") in (" " + text + " ")
    mutated = _SOFTEN.get(keyword[-1:], "")             # Turkish: kitap -> kitabı, kulüp -> kulübe, renk -> rengi
    softened = keyword[:-1] + mutated if mutated and len(keyword) >= MIN_PREFIX_LENGTH else ""
    for word in words:
        if word == keyword:
            return True
        if len(keyword) >= MIN_PREFIX_LENGTH and (word.startswith(keyword) or (softened and word.startswith(softened))):
            return True
    return False


def score_intent(intent: Any, text: str, words: Sequence[str]) -> int:
    """Return the score of one intent for an already normalised message."""
    score = 0
    if any(pattern.search(text) for pattern in intent.patterns):
        score += PATTERN_POINTS
    for keyword in intent.keywords:
        if keyword_found(keyword, words, text):
            score += KEYWORD_POINTS
    return score


def coverage_of(intent: Any, text: str, limit: Optional[int] = None) -> float:
    """Share of the (3+ letter) words of ``text`` that the intent's patterns and keywords explain."""
    spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)
             if len(m.group()) >= 3 and m.group() not in STOPWORDS and (limit is None or m.start() < limit)]
    if not spans:
        return 1.0
    covered = [False] * len(spans)
    for pattern in intent.patterns:
        for match in pattern.finditer(text):
            for i, (start, end) in enumerate(spans):
                if start < match.end() and end > match.start():
                    covered[i] = True
    words = [text[s:e] for s, e in spans]
    for keyword in intent.keywords:
        parts = keyword.split()
        for i, word in enumerate(words):
            if keyword_found(keyword, [word], word) or (len(parts) > 1 and word in parts):
                covered[i] = True
    return sum(covered) / len(spans)


def calibrate(score: int, runner_score: int, coverage: float, corrected: bool) -> float:
    """Turn the raw score into a 0..1 confidence (see the module docstring)."""
    if score <= 0:
        return 0.0
    value = 1 - math.exp(-0.7 * score)
    if runner_score:
        value *= 1 - 0.35 * (runner_score / score)
    value *= 0.5 + 0.5 * coverage
    if corrected:
        value *= 0.92
    return round(value, 3)


def _rank(text: str, intents: Sequence[Any]) -> tuple:
    """Return (best, best_score, runner_up, runner_score) for a normalised text."""
    words = text.split()
    best = runner = None
    best_score = runner_score = 0
    for intent in intents:
        score = score_intent(intent, text, words)
        if score > best_score:
            runner, runner_score = best, best_score
            best, best_score = intent, score
        elif score > runner_score:
            runner, runner_score = intent, score
    return best, best_score, runner, runner_score


_NEG_TR = re.compile(r"\b\S+\s+degil\b")
_NEG_EN = [re.compile(r"\b(?:don t|do not|dont|did not)\s+(?:mean|want|ask|asking|need)(?:\s+about)?\s+(?:the\s+|a\s+)?\S+"),
           re.compile(r"\bnot\s+(?:asking|talking|looking)\s+(?:about|for)\s+(?:the\s+|a\s+)?\S+"),
           re.compile(r"\bnot\s+(?:the\s+|a\s+|about\s+)?\S+")]


def strip_negated(text: str) -> str:
    """Remove the word a user rules out ("kütüphane değil yemekhane", "not the library") so it cannot win."""
    cleaned = _NEG_TR.sub(" ", text)
    for pattern in _NEG_EN:
        cleaned = pattern.sub(" ", cleaned)
    cleaned = " ".join(cleaned.split())
    return cleaned if len(cleaned) >= 3 else text


def expand_synonyms(text: str, groups: Sequence[Sequence[str]]) -> str:
    """Append the other members of every synonym group that has a member in ``text``."""
    if not groups:
        return text
    words = text.split()
    extra: List[str] = []
    for group in groups:
        present = [keyword_found(term, words, text) for term in group]
        if any(present):
            extra.extend(term for term, here in zip(group, present) if not here)
    return text + " " + " ".join(extra) if extra else text


class Lexicon:
    """All words the knowledge base has seen (patterns, keywords, examples, answers, synonyms)."""

    def __init__(self, words: Sequence[str]) -> None:
        self.words = frozenset(w for w in words if len(w) >= 3)
        self.prefixes = frozenset(w[:k] for w in self.words if len(w) >= 5 for k in range(4, len(w)))

    def knows(self, word: str) -> bool:
        if word in self.words or word in self.prefixes:
            return True
        return any(word[:k] in self.words for k in range(len(word) - 1, 3, -1))     # known stem + Turkish suffix


def unknown_share(text: str, lexicon: Lexicon) -> float:
    """Share of the content words of ``text`` that the knowledge base has never seen (0 = all known)."""
    content = [w for w in text.split() if len(w) >= 3 and w not in STOPWORDS and not w.isdigit()]
    if not content:
        return 0.0
    return sum(1 for w in content if not lexicon.knows(w)) / len(content)


def find_best_intent(message: str, intents: Sequence[Any], min_score: int = 1,
                     vocabulary: Optional[Sequence[str]] = None, synonyms: Sequence[Sequence[str]] = (),
                     lexicon: Optional[Lexicon] = None) -> MatchResult:
    """Return a MatchResult for the best intent (intent is None if too weak).

    When two intents have the same score, the one listed first in the JSON
    file wins, so the order of the file can be used to set priority.
    Pass the knowledge base ``vocabulary`` to switch typo correction on.
    """
    text = strip_negated(normalize(message))
    base_len = len(text)
    best, best_score, runner, runner_score = _rank(text, intents)
    corrected = False
    fixed = " ".join(correct_typos(text.split(), vocabulary)) if vocabulary else text
    if fixed != text:
        attempt = _rank(fixed, intents)
        if attempt[1] > best_score:
            (best, best_score, runner, runner_score), text, base_len, corrected = attempt, fixed, len(fixed), True
    if best_score < min_score and synonyms:
        # Nothing matched directly: try again with the synonyms of the words in the message.
        expanded = expand_synonyms(text, synonyms)
        attempt = _rank(expanded, intents)
        if attempt[1] > best_score:
            (best, best_score, runner, runner_score), text = attempt, expanded
    if best_score < min_score:
        return MatchResult(intent=None, score=best_score, text=text[:base_len])
    coverage = coverage_of(best, text, base_len)
    confidence = calibrate(best_score, runner_score, coverage, corrected)
    if best_score < PATTERN_POINTS and lexicon is not None and coverage < 0.5 and unknown_share(text[:base_len], lexicon) >= UNKNOWN_LIMIT:
        return MatchResult(intent=None, score=best_score, text=text[:base_len])
    return MatchResult(best, best_score, runner, runner_score, corrected, text[:base_len], coverage, confidence)
