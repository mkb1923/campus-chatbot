"""The Chatbot class: puts all the parts together.

For each user message ``reply()`` does:

    1. guess the language (Turkish / English)            -> language.py
    2. find the best intent with patterns and keywords    -> matcher.py
    3. pick one of the intent's answers in that language
       (or a fallback answer if nothing matched)
    4. after several misses in a row, add a hint listing the topics
    5. write the turn to the conversation log             -> conversation_log.py

Smarter behaviour
-----------------
* Typos are corrected using the words of the knowledge base (matcher.py).
* Follow-up questions ("what about weekends?") are answered from the
  ``followups`` of the topic that was discussed last.
* If two topics fit equally well the bot asks which one the user meant and
  understands "1", "2" or the topic name as the answer.
* ``respond()`` returns a ``Reply`` with the text plus metadata (topic,
  confidence, suggestions) for the web interface; ``reply()`` returns only
  the text.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from src.knowledge import Intent, KnowledgeBase
from src.language import detect_language
from src.matcher import PATTERN_POINTS, UNKNOWN_LIMIT, find_best_intent, strip_negated, unknown_share
from src.richtext import to_plain
from src.text_utils import normalize

HELP_TAG = "help"
EXIT_WORDS = {"exit", "quit", "q", "cikis", "cik", "kapat"}
SMALLTALK_TAGS = {"how_are_you", "acknowledge", "sorry"}
META_TAGS = {"greeting", "goodbye", "thanks", "help", "bot_identity"} | SMALLTALK_TAGS
MAX_FOLLOWUP_WORDS = 7
# V4: short elaboration questions ("how do I apply?", "and the price?") that only make sense after an answer.
ELABORATION = re.compile(r"\b(?:apply|application|requirements?|required|price|prices|cost|fee|fees|deadline|basvur\w*|gerek\w*|"
                         r"sart\w*|fiyat\w*|ucret\w*|son gun|son tarih|belge\w*|document\w*)\b")
# V4: one very general word that fits several topics -> ask which one is meant (topic tags, in the order offered).
GENERIC_TOPICS = {
    "hours": ("library_hours", "cafeteria_hours"), "saatler": ("library_hours", "cafeteria_hours"),
    "saat": ("library_hours", "cafeteria_hours"),
    "application": ("scholarships", "dormitory"), "basvuru": ("scholarships", "dormitory"),
    "form": ("scholarships", "dormitory"),
    "kayit": ("registration", "student_affairs"), "registration": ("registration", "student_affairs"),
    "card": ("student_id_card", "atm_bank"), "kart": ("student_id_card", "atm_bank"),
    "belge": ("diploma_pickup", "student_affairs"), "document": ("diploma_pickup", "student_affairs"),
    "ders": ("registration", "course_withdrawal"), "course": ("registration", "course_withdrawal"),
}
MAX_SUGGESTIONS = 4
_IDIOMS = re.compile(r"\b(?:lost and found|add and drop|add or drop)\b", re.IGNORECASE)
_SPLIT = re.compile(r"[?;,]|\b(?:ve|and|ayrıca|ayrica|also|plus)\b|\bbir de\b", re.IGNORECASE)
ORDINALS = {
    "1": 0, "bir": 0, "ilki": 0, "birincisi": 0, "first": 0, "one": 0,
    "2": 1, "iki": 1, "ikincisi": 1, "ikinci": 1, "second": 1, "two": 1,
}
CLARIFY = {
    "tr": "Şunlardan hangisini kastettin?\n  1) {a}\n  2) {b}\n(1 veya 2 yazabilirsin.)",
    "en": "Which of these do you mean?\n  1) {a}\n  2) {b}\n(You can type 1 or 2.)",
}


@dataclass
class Reply:
    """The bot's answer plus information the web interface can use."""
    text: str
    kind: str = "answer"        # answer | followup | multi | clarify | fallback | empty
    intent: Optional[str] = None
    confidence: str = "none"    # high | medium | low | none
    language: str = "tr"
    score: float = 0
    suggestions: List[str] = field(default_factory=list)
    confidence_score: float = 0.0          # calibrated 0..1
    intents: List[str] = field(default_factory=list)   # every topic used (several for kind "multi")
    category: Optional[str] = None         # category slug of the (first) topic
    topic_title: Optional[str] = None      # title of the (first) topic in the reply language
    corrected: bool = False                # a spelling mistake was corrected


def _titled(title: str, body: str) -> str:
    """Title line of one part of a multi-answer; answers that already start with a heading keep it."""
    return body if body.startswith("## ") else "## " + title + "\n" + body


class Chatbot:
    def __init__(self, knowledge: KnowledgeBase, logger: Any = None,
                 rng: Optional[random.Random] = None) -> None:
        """
        knowledge - a KnowledgeBase from knowledge.load_knowledge()
        logger    - a ConversationLogger, or None to not log (used in tests)
        rng       - a random.Random object; tests pass a seeded one so the
                    chosen answers are always the same
        """
        self.kb = knowledge
        self.logger = logger
        self.rng = rng or random.Random()
        self.language: str = knowledge.settings["default_language"]
        self.misses_in_a_row = 0
        self.last_intent: Optional[str] = None     # topic of the last answer (for follow-ups)
        self.pending: List[str] = []               # tags offered in a clarification question

    # ----- state (lets a web server keep the bot stateless) --------------

    def get_state(self) -> Dict[str, Any]:
        return {"language": self.language, "misses": self.misses_in_a_row,
                "last": self.last_intent, "pending": list(self.pending)}

    def set_state(self, state: Any) -> None:
        """Restore a state from ``get_state``; anything invalid is ignored."""
        if not isinstance(state, dict):
            return
        if state.get("language") in ("tr", "en"):
            self.language = state["language"]
        misses = state.get("misses")
        if isinstance(misses, int) and not isinstance(misses, bool) and 0 <= misses <= 1000:
            self.misses_in_a_row = misses
        last = state.get("last")
        self.last_intent = last if isinstance(last, str) and self.kb.get(last) else None
        pending = state.get("pending")
        if isinstance(pending, list):
            self.pending = [t for t in pending[:2] if isinstance(t, str) and self.kb.get(t)]

    # ----- helpers -------------------------------------------------------

    def topic_list(self, language: str) -> str:
        """Bullet list of every topic title, used by the help answer."""
        titles = [intent.title[language] for intent in self.kb.intents
                  if intent.tag != HELP_TAG and intent.tag not in SMALLTALK_TAGS]
        return "\n".join("  - " + title for title in titles)

    def _fill(self, text: str, language: str) -> str:
        """Replace {bot_name} and {topics} placeholders in an answer."""
        return (text.replace("{bot_name}", self.kb.bot_name)
                    .replace("{topics}", self.topic_list(language)))

    def suggestions(self, language: str, count: int = 3, offset: int = 0) -> List[str]:
        """Example questions of campus topics, starting at ``offset`` (no randomness)."""
        pool = [i.examples[language][0] for i in self.kb.intents
                if i.tag not in META_TAGS and i.examples.get(language)]
        if not pool:
            return []
        return [pool[(offset + n) % len(pool)] for n in range(min(count, len(pool)))]

    def related(self, intent: Intent, language: str, count: int, skip: Optional[set] = None) -> List[str]:
        """Example questions of other topics: same category first, then the rest (deterministic)."""
        skip = skip or set()
        others = [i for i in self.kb.intents if i is not intent and i.tag not in META_TAGS
                  and i.examples.get(language)]
        others.sort(key=lambda i: (i.category != intent.category,))      # stable: same category first
        result = []
        for other in others:
            text = other.examples[language][0]
            if text not in skip and len(result) < count:
                result.append(text)
        return result

    def context_suggestions(self, intent: Intent, language: str, used_label: str = "") -> List[str]:
        """Chips after an answer: this topic's follow-up questions, then related topics."""
        chips = [f.label[language] for f in intent.followups
                 if f.label.get(language) and f.label[language] != used_label][:3]
        chips += self.related(intent, language, MAX_SUGGESTIONS - len(chips), set(chips))
        return chips[:MAX_SUGGESTIONS]

    def greeting(self) -> str:
        """First message shown when the program starts."""
        return self._fill(
            "Merhaba! Ben {bot_name}, kampüs asistanıyım. Sorunu yazabilirsin; "
            "konuları görmek için 'yardım', çıkmak için 'çıkış' yaz.\n"
            "Hi! I'm {bot_name}. Ask me about the campus in Turkish or English "
            "('help' for topics, 'exit' to quit).\n"
            "Not / Note: Mesajlar kayıt dosyasına yazılır, kişisel bilgi paylaşma. "
            "Messages are logged, please do not share personal data.",
            self.language,
        )

    @staticmethod
    def is_exit(message: str) -> bool:
        """True if the user wants to end the chat."""
        return normalize(message) in EXIT_WORDS

    def _resolve_pending(self, message: str) -> Optional[Intent]:
        """After a clarification question: which offered topic did the user pick?"""
        offered = [self.kb.get(tag) for tag in self.pending]
        offered = [intent for intent in offered if intent is not None]
        text = normalize(message)
        if text in ORDINALS and ORDINALS[text] < len(offered):
            return offered[ORDINALS[text]]
        for intent in offered:
            if text and text in {normalize(t) for t in intent.title.values()}:
                return intent
        return None

    def _followup(self, text: str, lang: str) -> Optional[Tuple[str, str]]:
        """(answer, chip label used) for a short follow-up question, or None."""
        intent = self.kb.get(self.last_intent) if self.last_intent else None
        if intent is None or len(text.split()) > MAX_FOLLOWUP_WORDS:
            return None
        for followup in intent.followups:
            if any(p.search(text) for p in followup.patterns):
                return self.rng.choice(followup.responses[lang]), followup.label.get(lang, "")
        return None

    def _multi(self, message: str, vocabulary: Any) -> List[Intent]:
        """Topics of a message that asks several things ("library hours and the shuttle"), else []."""
        if strip_negated(normalize(message)) != normalize(message):          # "not the library, the cafeteria"
            return []
        protected = _IDIOMS.sub(lambda m: m.group().replace(" ", "_"), message)
        parts = [part.strip().replace("_", " ") for part in _SPLIT.split(protected) if len(part.strip()) >= 4]
        if not 2 <= len(parts) <= 4:
            return []
        found: List[Intent] = []
        for part in parts:
            result = find_best_intent(part, self.kb.intents, self.kb.settings["min_score"], vocabulary, self.kb.synonyms,
                                      self.kb.lexicon)
            if (result.intent is not None and result.intent.tag not in META_TAGS
                    and (result.score >= PATTERN_POINTS or (result.score >= 1 and result.coverage >= 0.5 and len(part.split()) >= 2))
                    and result.intent not in found):
                found.append(result.intent)
        return found if len(found) >= 2 else []

    # ----- main methods --------------------------------------------------

    def respond(self, message: str) -> Reply:
        """Answer one user message and return the answer with its metadata."""
        message = message.strip()
        if not message:
            return Reply("...", kind="empty", language=self.language)

        self.language = detect_language(message, previous=self.language)
        lang = self.language
        vocabulary = self.kb.vocabulary if self.kb.settings.get("typo_tolerance") else None
        result = find_best_intent(message, self.kb.intents, self.kb.settings["min_score"], vocabulary, self.kb.synonyms,
                                  self.kb.lexicon)
        if (result.intent is not None and result.intent.tag in SMALLTALK_TAGS | {"thanks", "greeting"} and len(message.split()) >= 4):
            # "ok and where is the health centre": a polite opener must not hide the real question
            rest = find_best_intent(message, [i for i in self.kb.intents if i.tag not in META_TAGS],
                                    self.kb.settings["min_score"], vocabulary, self.kb.synonyms, self.kb.lexicon)
            if rest.intent is not None and rest.score >= 1:
                result = rest
        reply = Reply("", language=lang, score=result.score, confidence_score=result.confidence_score,
                      corrected=result.corrected)
        several = self._multi(message, vocabulary) if not self.pending else []

        chosen: Optional[Intent] = self._resolve_pending(message) if self.pending else None
        pending_was = bool(self.pending)
        self.pending = []
        if chosen is None and pending_was and result.intent is not None and not result.ambiguous:
            chosen = result.intent

        used_label = ""
        if chosen is not None:                                  # answer to a clarification
            reply.kind, reply.intent, reply.confidence = "answer", chosen.tag, "medium"
            reply.text = self.rng.choice(chosen.responses[lang])
        elif several:                                           # several questions in one message
            reply.kind, reply.intent, reply.confidence = "multi", several[0].tag, "medium"
            reply.intents = [i.tag for i in several]
            reply.text = "\n\n".join(_titled(i.title[lang], self.rng.choice(i.responses[lang])) for i in several)
        else:
            followup = None
            same_topic = result.intent is None or result.intent.tag == self.last_intent
            if same_topic and result.score < PATTERN_POINTS:
                followup = self._followup(result.text or normalize(message), lang)
            norm = normalize(message)
            generic = GENERIC_TOPICS.get(norm) if result.score < PATTERN_POINTS else None
            if followup is None and result.intent is None and self.last_intent and ELABORATION.search(norm) \
                    and len(norm.split()) <= MAX_FOLLOWUP_WORDS and self.kb.lexicon is not None \
                    and unknown_share(norm, self.kb.lexicon) < UNKNOWN_LIMIT:
                # V4: an elaboration of the previous topic -> repeat that topic's answer (low confidence, never invented)
                again = self.kb.get(self.last_intent)
                followup = (self.rng.choice(again.responses[lang]), "")
            if followup is not None:
                reply.kind, reply.intent, reply.confidence = "followup", self.last_intent, "medium"
                reply.text, used_label = followup
            elif generic and all(self.kb.get(t) for t in generic):
                first, second = (self.kb.get(t) for t in generic)
                self.pending = [first.tag, second.tag]
                reply.kind, reply.confidence = "clarify", "low"
                reply.text = CLARIFY[lang].format(a=first.title[lang], b=second.title[lang])
                reply.suggestions = [first.title[lang], second.title[lang]]
            elif result.intent is not None and result.ambiguous and result.score < PATTERN_POINTS:
                first, second = result.intent, result.runner_up
                self.pending = [first.tag, second.tag]
                reply.kind, reply.confidence = "clarify", "low"
                reply.text = CLARIFY[lang].format(a=first.title[lang], b=second.title[lang])
                reply.suggestions = [first.title[lang], second.title[lang]]
            elif result.intent is not None:
                reply.kind, reply.intent, reply.confidence = "answer", result.intent.tag, result.confidence
                reply.text = self.rng.choice(result.intent.responses[lang])
            else:
                reply.kind = "fallback"
                reply.text = self.rng.choice(self.kb.fallback[lang])
                reply.suggestions = self.suggestions(lang, offset=self.misses_in_a_row)

        if reply.kind == "fallback":
            self.misses_in_a_row += 1
            if self.misses_in_a_row >= self.kb.settings["fallbacks_before_help"]:
                reply.text += "\n" + self.kb.help_hint[lang]
        elif reply.kind != "clarify":
            self.misses_in_a_row = 0
            self.last_intent = reply.intents[-1] if reply.kind == "multi" else reply.intent

        if reply.kind in ("followup", "multi") or chosen is not None:
            reply.confidence_score = 0.6          # fixed "medium" value: these paths have no match score
        topic = self.kb.get(reply.intent) if reply.intent else None
        if topic is not None:
            reply.topic_title, reply.category = topic.title[lang], topic.category
            if not reply.intents:
                reply.intents = [topic.tag]
            if reply.kind in ("answer", "followup", "multi"):
                reply.suggestions = self.context_suggestions(topic, lang, used_label)

        reply.text = self._fill(reply.text, lang)
        if self.logger is not None:
            tag = reply.intent or ("clarify" if reply.kind == "clarify" else None)
            self.logger.log(message, to_plain(reply.text), tag, result.score, lang)
        return reply

    def reply(self, message: str) -> str:
        """Return the bot's answer text to one user message."""
        return self.respond(message).text
