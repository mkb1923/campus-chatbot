"""Loading and checking the knowledge base (data/intents.json).

The chatbot knows nothing by itself: every question it understands and every
answer it gives is written in the JSON file. This module reads that file,
checks that it is complete, and turns each entry into an ``Intent`` object
that the matcher can use quickly.

An "intent" is one kind of question, for example "when is the library
open?". It has:
    tag       - a short unique name, e.g. "library_hours"
    title     - a human readable name in Turkish and English (used by "help")
    patterns  - regular expressions; if one matches, the intent is very likely
    keywords  - single words; each one found in the message adds a point
    responses - possible answers in Turkish ("tr") and English ("en")
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from src.text_utils import fold, normalize

LANGUAGES = ("tr", "en")


@dataclass
class Intent:
    tag: str
    title: dict
    patterns: list          # compiled regular expressions
    keywords: list          # normalised keywords
    responses: dict         # {"tr": [...], "en": [...]}


@dataclass
class KnowledgeBase:
    bot_name: str
    settings: dict
    fallback: dict          # {"tr": [...], "en": [...]}
    help_hint: dict         # {"tr": "...", "en": "..."}
    intents: list = field(default_factory=list)

    def get(self, tag):
        """Return the intent with this tag, or None."""
        for intent in self.intents:
            if intent.tag == tag:
                return intent
        return None


DEFAULT_SETTINGS = {
    "default_language": "tr",
    "min_score": 1,               # below this score we use a fallback answer
    "fallbacks_before_help": 2,   # after this many misses in a row, show topics
}


def _require(condition, message):
    if not condition:
        raise ValueError("intents.json: " + message)


def _check_languages(value, where):
    """Each text block must exist in both languages and must not be empty."""
    _require(isinstance(value, dict), where + " must be an object with 'tr' and 'en'")
    for lang in LANGUAGES:
        _require(lang in value and value[lang], where + " is missing language '" + lang + "'")


def _build_intent(raw, index):
    where = "intent #" + str(index + 1)
    _require(isinstance(raw, dict), where + " must be an object")
    _require(isinstance(raw.get("tag"), str) and raw["tag"], where + " needs a 'tag'")
    where = "intent '" + raw["tag"] + "'"

    _check_languages(raw.get("title"), where + " title")
    _check_languages(raw.get("responses"), where + " responses")
    for lang in LANGUAGES:
        _require(isinstance(raw["responses"][lang], list),
                 where + " responses['" + lang + "'] must be a list")

    patterns = raw.get("patterns", [])
    keywords = raw.get("keywords", [])
    _require(patterns or keywords, where + " needs at least one pattern or keyword")

    compiled = []
    for pattern in patterns:
        try:
            # Patterns are folded the same way as user messages, so authors can
            # write "kütüphane" in the JSON and it still matches "kutuphane".
            compiled.append(re.compile(fold(pattern)))
        except re.error as error:
            raise ValueError(where + ": bad regular expression " + repr(pattern) + ": " + str(error))

    return Intent(
        tag=raw["tag"],
        title=raw["title"],
        patterns=compiled,
        keywords=[normalize(word) for word in keywords],
        responses=raw["responses"],
    )


def load_knowledge(path):
    """Read and check the JSON knowledge base. Raises ValueError on problems."""
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        raise ValueError("knowledge file not found: " + str(path))
    except json.JSONDecodeError as error:
        raise ValueError("knowledge file is not valid JSON: " + str(error))

    _require(isinstance(data, dict), "top level must be an object")
    _require(isinstance(data.get("intents"), list) and data["intents"], "needs a non-empty 'intents' list")
    _check_languages(data.get("fallback"), "fallback")
    _check_languages(data.get("help_hint"), "help_hint")

    settings = dict(DEFAULT_SETTINGS)
    settings.update(data.get("settings", {}))
    _require(settings["default_language"] in LANGUAGES, "default_language must be 'tr' or 'en'")

    intents = [_build_intent(raw, i) for i, raw in enumerate(data["intents"])]
    tags = [intent.tag for intent in intents]
    duplicates = sorted({tag for tag in tags if tags.count(tag) > 1})
    _require(not duplicates, "duplicate tags: " + ", ".join(duplicates))

    return KnowledgeBase(
        bot_name=data.get("bot_name", "CampusBot"),
        settings=settings,
        fallback=data["fallback"],
        help_hint=data["help_hint"],
        intents=intents,
    )
