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
"""

from dataclasses import dataclass

from src.text_utils import normalize

PATTERN_POINTS = 3
KEYWORD_POINTS = 1
MIN_PREFIX_LENGTH = 4   # shorter keywords must match the whole word


@dataclass
class MatchResult:
    intent: object      # the Intent, or None when nothing matched
    score: int


def keyword_found(keyword, words, text):
    """Is this (normalised) keyword in the message?

    ``words`` is the list of words of the normalised message and ``text`` is
    the whole normalised message.
    """
    if " " in keyword:
        # Multi-word keyword such as "ogrenci isleri": look for the phrase.
        return (" " + keyword + " ") in (" " + text + " ")
    for word in words:
        if word == keyword:
            return True
        if len(keyword) >= MIN_PREFIX_LENGTH and word.startswith(keyword):
            return True
    return False


def score_intent(intent, text, words):
    """Return the score of one intent for an already normalised message."""
    score = 0
    if any(pattern.search(text) for pattern in intent.patterns):
        score += PATTERN_POINTS
    for keyword in intent.keywords:
        if keyword_found(keyword, words, text):
            score += KEYWORD_POINTS
    return score


def find_best_intent(message, intents, min_score=1):
    """Return a MatchResult for the best intent (intent is None if too weak).

    When two intents have the same score, the one listed first in the JSON
    file wins, so the order of the file can be used to set priority.
    """
    text = normalize(message)
    words = text.split()
    best_intent, best_score = None, 0
    for intent in intents:
        score = score_intent(intent, text, words)
        if score > best_score:
            best_intent, best_score = intent, score
    if best_score < min_score:
        return MatchResult(intent=None, score=best_score)
    return MatchResult(intent=best_intent, score=best_score)
