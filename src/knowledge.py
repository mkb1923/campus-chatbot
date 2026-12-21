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
    examples  - (optional) sample questions per language; used for the web
                suggestions and checked by ``--validate``
    followups - (optional) short answers for follow-up questions such as
                "what about weekends?" asked right after this topic
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Pattern, Tuple

from src.text_utils import fold, normalize

LANGUAGES = ("tr", "en")


@dataclass
class Category:
    """A group of campus services (library, dining ...), used by the web interface."""
    slug: str
    title: Dict[str, str]
    icon: str = "info"


@dataclass
class FollowUp:
    patterns: List[Pattern[str]]
    responses: Dict[str, List[str]]
    label: Dict[str, str] = field(default_factory=dict)   # short chip text, e.g. "Weekends?"


@dataclass
class Intent:
    tag: str
    title: Dict[str, str]
    patterns: List[Pattern[str]]     # compiled regular expressions
    keywords: List[str]              # normalised keywords
    responses: Dict[str, List[str]]  # {"tr": [...], "en": [...]}
    examples: Dict[str, List[str]] = field(default_factory=dict)
    followups: List[FollowUp] = field(default_factory=list)
    category: Optional[str] = None      # slug of a Category


@dataclass
class KnowledgeBase:
    bot_name: str
    settings: Dict[str, Any]
    fallback: Dict[str, List[str]]   # {"tr": [...], "en": [...]}
    help_hint: Dict[str, str]        # {"tr": "...", "en": "..."}
    intents: List[Intent] = field(default_factory=list)
    vocabulary: Tuple[str, ...] = ()  # known words, used for typo correction
    lexicon: Any = None               # matcher.Lexicon of every word the knowledge base contains
    synonyms: Tuple[Tuple[str, ...], ...] = ()  # groups of words with the same meaning (normalised)
    categories: List[Category] = field(default_factory=list)
    demo_data: bool = False           # True: the campus information is fictional

    def get(self, tag: str) -> Optional[Intent]:
        """Return the intent with this tag, or None."""
        for intent in self.intents:
            if intent.tag == tag:
                return intent
        return None


DEFAULT_SETTINGS = {
    "default_language": "tr",
    "min_score": 1,               # below this score we use a fallback answer
    "fallbacks_before_help": 2,   # after this many misses in a row, show topics
    "typo_tolerance": True,       # correct small spelling mistakes
}


def _require(condition: Any, message: str) -> None:
    if not condition:
        raise ValueError("intents.json: " + message)


def _check_languages(value: Any, where: str) -> None:
    """Each text block must exist in both languages and must not be empty."""
    _require(isinstance(value, dict), where + " must be an object with 'tr' and 'en'")
    for lang in LANGUAGES:
        _require(lang in value and value[lang], where + " is missing language '" + lang + "'")


def _compile(pattern: Any, where: str) -> Pattern[str]:
    _require(isinstance(pattern, str) and pattern, where + ": patterns must be non-empty strings")
    try:
        # Patterns are folded the same way as user messages, so authors can
        # write "kütüphane" in the JSON and it still matches "kutuphane".
        return re.compile(fold(pattern))
    except re.error as error:
        raise ValueError(where + ": bad regular expression " + repr(pattern) + ": " + str(error))


def _build_followups(raw: Any, where: str) -> List[FollowUp]:
    _require(isinstance(raw, list), where + " followups must be a list")
    result = []
    for number, item in enumerate(raw, 1):
        label = where + " followup #" + str(number)
        _require(isinstance(item, dict), label + " must be an object")
        _check_languages(item.get("responses"), label + " responses")
        patterns = item.get("patterns")
        _require(isinstance(patterns, list) and patterns, label + " needs patterns")
        for lang in LANGUAGES:
            _require(isinstance(item["responses"][lang], list), label + " responses must be lists")
        labels = item.get("label", {})
        _require(isinstance(labels, dict) and all(isinstance(v, str) for v in labels.values()),
                 label + " label must be {'tr': '...', 'en': '...'}")
        result.append(FollowUp([_compile(p, label) for p in patterns], item["responses"], dict(labels)))
    return result


def build_vocabulary(intents: List[Intent], synonyms: Tuple[Tuple[str, ...], ...] = ()) -> Tuple[str, ...]:
    """Words (5+ letters) of all keywords and pattern literals, for typo correction."""
    words = set()
    for intent in intents:
        for keyword in intent.keywords:
            words.update(w for w in keyword.split() if len(w) >= 4 and w.isalpha())
        for pattern in intent.patterns:
            source = re.sub(r"\\[a-zA-Z]", " ", pattern.pattern)
            words.update(w for w in re.findall(r"[a-z]+", source) if len(w) >= 4)
    for group in synonyms:
        for term in group:
            words.update(w for w in term.split() if len(w) >= 4 and w.isalpha())
    return tuple(sorted(words))


def build_lexicon(intents: List[Intent], synonyms: Tuple[Tuple[str, ...], ...] = ()) -> Any:
    """Every word of patterns, keywords, examples, answers, titles and synonyms (normalised)."""
    from src.matcher import Lexicon
    words = set()
    for intent in intents:
        texts = list(intent.keywords) + [p.pattern for p in intent.patterns]
        for lang in LANGUAGES:
            texts += [intent.title.get(lang, "")] + intent.responses.get(lang, []) + intent.examples.get(lang, [])
        for followup in intent.followups:
            texts += [p.pattern for p in followup.patterns] + list(followup.label.values())
        for text in texts:
            words.update(re.findall(r"[a-z]{3,}", normalize(re.sub(r"\\[a-zA-Z]", " ", text))))
    for group in synonyms:
        for term in group:
            words.update(term.split())
    return Lexicon(sorted(words))


def _build_intent(raw: Any, index: int) -> Intent:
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

    compiled = [_compile(pattern, where) for pattern in patterns]
    examples = raw.get("examples", {})
    _require(isinstance(examples, dict) and all(
        isinstance(examples.get(lang, []), list) and all(isinstance(x, str) for x in examples.get(lang, []))
        for lang in LANGUAGES), where + " examples must be {'tr': [...], 'en': [...]} lists of strings")
    followups = _build_followups(raw.get("followups", []), where)

    return Intent(
        tag=raw["tag"],
        title=raw["title"],
        patterns=compiled,
        keywords=[normalize(word) for word in keywords],
        responses=raw["responses"],
        examples={lang: list(examples.get(lang, [])) for lang in LANGUAGES},
        followups=followups,
        category=raw.get("category") if isinstance(raw.get("category"), str) else None,
    )


def load_knowledge(path: Any) -> KnowledgeBase:
    """Read and check the JSON knowledge base. Raises ValueError on problems."""
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError:
        raise ValueError("knowledge file not found: " + str(path))
    except json.JSONDecodeError as error:
        raise ValueError("knowledge file is not valid JSON: " + str(error))
    return build_knowledge(data)


def _build_categories(raw: Any) -> List[Category]:
    _require(isinstance(raw, list), "'categories' must be a list")
    categories = []
    for number, item in enumerate(raw, 1):
        where = "category #" + str(number)
        _require(isinstance(item, dict), where + " must be an object")
        slug = item.get("slug")
        _require(isinstance(slug, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", slug or ""),
                 where + " needs a 'slug' (lowercase letters, digits, - or _)")
        _check_languages(item.get("title"), where + " title")
        icon = item.get("icon", "info")
        _require(isinstance(icon, str) and re.fullmatch(r"[a-z0-9-]{1,30}", icon), where + " has a bad icon name")
        categories.append(Category(slug, item["title"], icon))
    slugs = [c.slug for c in categories]
    _require(len(slugs) == len(set(slugs)), "duplicate category slugs")
    return categories


def _build_synonyms(raw: Any) -> Tuple[Tuple[str, ...], ...]:
    """``"synonyms": [["otopark", "park yeri", "car park"], ...]`` -> normalised groups."""
    _require(isinstance(raw, list), "'synonyms' must be a list of word lists")
    groups = []
    for number, group in enumerate(raw, 1):
        _require(isinstance(group, list) and 2 <= len(group) <= 30 and all(isinstance(t, str) for t in group),
                 "synonym group #%d must be a list of 2 to 30 strings" % number)
        terms = tuple(dict.fromkeys(normalize(t) for t in group if normalize(t)))
        _require(len(terms) >= 2 and all(len(t) <= 40 for t in terms), "synonym group #%d needs 2+ words of at most 40 characters" % number)
        groups.append(terms)
    _require(len(groups) <= 400, "too many synonym groups (maximum 400)")
    return tuple(groups)


def build_knowledge(data: Any) -> KnowledgeBase:
    """Check a knowledge dictionary (the content of intents.json) and build a KnowledgeBase."""
    _require(isinstance(data, dict), "top level must be an object")
    _require(isinstance(data.get("intents"), list) and data["intents"], "needs a non-empty 'intents' list")
    _check_languages(data.get("fallback"), "fallback")
    _check_languages(data.get("help_hint"), "help_hint")

    settings = dict(DEFAULT_SETTINGS)
    settings.update(data.get("settings", {}))
    _require(settings["default_language"] in LANGUAGES, "default_language must be 'tr' or 'en'")

    intents = [_build_intent(raw, i) for i, raw in enumerate(data["intents"])]
    intents = [intent for intent, raw in zip(intents, data["intents"]) if raw.get("enabled", True) is not False]
    _require(bool(intents), "needs at least one enabled intent")
    tags = [intent.tag for intent in intents]
    duplicates = sorted({tag for tag in tags if tags.count(tag) > 1})
    _require(not duplicates, "duplicate tags: " + ", ".join(duplicates))

    synonyms = _build_synonyms(data.get("synonyms", []))
    categories = _build_categories(data.get("categories", []))
    known = {c.slug for c in categories}
    for intent in intents:
        _require(intent.category is None or intent.category in known,
                 "intent '" + intent.tag + "' uses an unknown category '" + str(intent.category) + "'")

    return KnowledgeBase(
        bot_name=data.get("bot_name", "CampusBot"),
        settings=settings,
        fallback=data["fallback"],
        help_hint=data["help_hint"],
        intents=intents,
        vocabulary=build_vocabulary(intents, synonyms),
        synonyms=synonyms,
        lexicon=build_lexicon(intents, synonyms),
        categories=categories,
        demo_data=bool(data.get("demo_data", False)),
    )
