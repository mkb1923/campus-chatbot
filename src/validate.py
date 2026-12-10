"""Quality checks for the knowledge base (``python main.py --validate``).

``load_knowledge`` already refuses broken files (missing language, bad regex,
duplicate tags). This module looks for *quality* problems that do not stop the
bot from starting but make it behave badly:

Errors (exit code 1)
    * a pattern that matches an empty message (it would match everything)
    * an intent that is unreachable: none of its example questions is
      answered by that intent
    * a keyword that becomes empty after normalising

Warnings
    * an intent without example questions (it cannot be checked)
    * an example that is answered by another intent, or is a tie
    * a keyword or pattern that is shared by several intents
    * a pattern of one intent that also matches an example of another intent
    * a pattern that is very slow on long input (possible ReDoS)
    * an intent whose example questions contain duplicates
"""

from __future__ import annotations

import time
from typing import Dict, List, Tuple

from src.knowledge import LANGUAGES, KnowledgeBase
from src.matcher import find_best_intent
from src.text_utils import normalize

SLOW_SECONDS = 0.25
STRESS_TEXT = ("a " * 400) + "kutuphane " * 50


def validate_knowledge(kb: KnowledgeBase) -> Tuple[List[str], List[str]]:
    """Return ``(errors, warnings)`` as lists of readable messages."""
    errors: List[str] = []
    warnings: List[str] = []
    min_score = kb.settings["min_score"]

    keyword_owner: Dict[str, List[str]] = {}
    pattern_owner: Dict[str, List[str]] = {}
    for intent in kb.intents:
        for keyword in intent.keywords:
            if not keyword:
                errors.append("%s: a keyword is empty after normalising" % intent.tag)
            keyword_owner.setdefault(keyword, []).append(intent.tag)
        for pattern in intent.patterns:
            pattern_owner.setdefault(pattern.pattern, []).append(intent.tag)
            if pattern.search(""):
                errors.append("%s: pattern %r matches an empty message" % (intent.tag, pattern.pattern))
            started = time.perf_counter()
            pattern.search(STRESS_TEXT)
            if time.perf_counter() - started > SLOW_SECONDS:
                warnings.append("%s: pattern %r is slow on long input" % (intent.tag, pattern.pattern))

    for keyword, owners in sorted(keyword_owner.items()):
        if keyword and len(set(owners)) > 1:
            warnings.append("keyword %r is used by several intents: %s" % (keyword, ", ".join(sorted(set(owners)))))
    for source, owners in sorted(pattern_owner.items()):
        if len(set(owners)) > 1:
            warnings.append("pattern %r is used by several intents: %s" % (source, ", ".join(sorted(set(owners)))))

    for intent in kb.intents:
        examples = [(lang, text) for lang in LANGUAGES for text in intent.examples.get(lang, [])]
        if not examples:
            warnings.append("%s: no example questions, reachability cannot be checked" % intent.tag)
            continue
        if len({normalize(text) for _, text in examples}) != len(examples):
            warnings.append("%s: duplicate example questions" % intent.tag)
        reached = 0
        for _lang, text in examples:
            result = find_best_intent(text, kb.intents, min_score, kb.vocabulary, kb.synonyms, kb.lexicon)
            if result.intent is intent and not result.ambiguous:
                reached += 1
            elif result.intent is None:
                warnings.append("%s: example %r is not understood at all" % (intent.tag, text))
            elif result.intent is not intent:
                warnings.append("%s: example %r is answered by %r instead" % (intent.tag, text, result.intent.tag))
            else:
                warnings.append("%s: example %r ties with %r" % (intent.tag, text, result.runner_up.tag))
        if reached == 0:
            errors.append("%s: unreachable, none of its %d example(s) leads to it" % (intent.tag, len(examples)))

    # Follow-up chips are sent as messages, so each label must trigger its own follow-up.
    for intent in kb.intents:
        for number, followup in enumerate(intent.followups, 1):
            for lang in LANGUAGES:
                label = followup.label.get(lang)
                if label and not any(p.search(normalize(label)) for p in followup.patterns):
                    errors.append("%s: follow-up #%d label %r does not match its own patterns" % (intent.tag, number, label))

    # A pattern of intent A that also matches an example of intent B.
    for intent in kb.intents:
        for other in kb.intents:
            if other is intent:
                continue
            for lang in LANGUAGES:
                for text in other.examples.get(lang, []):
                    normal = normalize(text)
                    if any(p.search(normal) for p in intent.patterns):
                        warnings.append("%s: a pattern also matches %s's example %r" % (intent.tag, other.tag, text))
    return errors, sorted(set(warnings))
