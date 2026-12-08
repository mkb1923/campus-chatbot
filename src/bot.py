"""The Chatbot class: puts all the parts together.

For each user message ``reply()`` does:

    1. guess the language (Turkish / English)            -> language.py
    2. find the best intent with patterns and keywords    -> matcher.py
    3. pick one of the intent's answers in that language
       (or a fallback answer if nothing matched)
    4. after several misses in a row, add a hint listing the topics
    5. write the turn to the conversation log             -> conversation_log.py
"""

import random

from src.language import detect_language
from src.matcher import find_best_intent
from src.text_utils import normalize

HELP_TAG = "help"
EXIT_WORDS = {"exit", "quit", "q", "cikis", "cik", "kapat"}


class Chatbot:
    def __init__(self, knowledge, logger=None, rng=None):
        """
        knowledge - a KnowledgeBase from knowledge.load_knowledge()
        logger    - a ConversationLogger, or None to not log (used in tests)
        rng       - a random.Random object; tests pass a seeded one so the
                    chosen answers are always the same
        """
        self.kb = knowledge
        self.logger = logger
        self.rng = rng or random.Random()
        self.language = knowledge.settings["default_language"]
        self.misses_in_a_row = 0

    # ----- helpers -------------------------------------------------------

    def topic_list(self, language):
        """Bullet list of every topic title, used by the help answer."""
        titles = [intent.title[language] for intent in self.kb.intents
                  if intent.tag != HELP_TAG]
        return "\n".join("  - " + title for title in titles)

    def _fill(self, text, language):
        """Replace {bot_name} and {topics} placeholders in an answer."""
        return (text.replace("{bot_name}", self.kb.bot_name)
                    .replace("{topics}", self.topic_list(language)))

    def greeting(self):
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
    def is_exit(message):
        """True if the user wants to end the chat."""
        return normalize(message) in EXIT_WORDS

    # ----- main method ---------------------------------------------------

    def reply(self, message):
        """Return the bot's answer to one user message."""
        message = message.strip()
        if not message:
            return "..."

        self.language = detect_language(message, previous=self.language)
        lang = self.language
        result = find_best_intent(message, self.kb.intents, self.kb.settings["min_score"])

        if result.intent is not None:
            self.misses_in_a_row = 0
            answer = self.rng.choice(result.intent.responses[lang])
            tag = result.intent.tag
        else:
            self.misses_in_a_row += 1
            answer = self.rng.choice(self.kb.fallback[lang])
            if self.misses_in_a_row >= self.kb.settings["fallbacks_before_help"]:
                answer += "\n" + self.kb.help_hint[lang]
            tag = None

        answer = self._fill(answer, lang)
        if self.logger is not None:
            self.logger.log(message, answer, tag, result.score, lang)
        return answer
