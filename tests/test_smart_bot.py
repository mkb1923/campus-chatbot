"""Tests for typo tolerance, confidence, follow-ups, ambiguity and bot state."""

import random
import unittest
from pathlib import Path

from src.bot import Chatbot
from src.knowledge import load_knowledge
from src.matcher import correct_word, edit_distance, find_best_intent

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "intents.json"

TYPO_CASES = [
    ("kütüpane kaçta açılıyor", "library_hours"),
    ("kutuphne kaca kadar acik", "library_hours"),
    ("yemekane saat kaçta", "cafeteria_hours"),
    ("libary opening hours", "library_hours"),
    ("exam rooom when", "exams"),
    ("parkng nerede", "parking"),
    ("wifi çalışmıyo", "wifi"),
    ("finel sinavi ne zaman", "exams"),
    ("registraton for course", "registration"),
]
NOT_UNDERSTOOD = ["hava nasıl", "asdf qwerty", "dolar kaç lira", "what is the weather", "kediler sevimli",
                  "12345", "!!!"]


class EditDistanceTests(unittest.TestCase):
    def test_distances(self):
        self.assertEqual(edit_distance("kitap", "kitap", 2), 0)
        self.assertEqual(edit_distance("kitap", "kitp", 2), 1)
        self.assertEqual(edit_distance("kitap", "ktiap", 2), 1)      # swap counts once
        self.assertGreater(edit_distance("kitap", "masa", 2), 2)

    def test_correct_word_rules(self):
        vocab = ("kutuphane", "library", "yemekhane")
        self.assertEqual(correct_word("kutupane", vocab), "kutuphane")
        self.assertEqual(correct_word("libary", vocab), "library")
        self.assertEqual(correct_word("kutuphanede", vocab), "kutuphanede")   # valid suffix: unchanged
        self.assertEqual(correct_word("abc", vocab), "abc")                   # too short
        self.assertEqual(correct_word("masa1", vocab), "masa1")               # not alphabetic
        self.assertEqual(correct_word("tamamen", vocab), "tamamen")           # nothing close


class TypoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = load_knowledge(DATA_FILE)

    def match(self, message):
        return find_best_intent(message, self.kb.intents, 1, self.kb.vocabulary)

    def test_typos_are_understood(self):
        for message, expected in TYPO_CASES:
            with self.subTest(message=message):
                result = self.match(message)
                self.assertEqual(result.intent.tag if result.intent else None, expected)

    def test_typo_correction_can_be_switched_off(self):
        plain = find_best_intent("libary opening hours", self.kb.intents, 1)
        self.assertLess(plain.score, self.match("libary opening hours").score)

    def test_unrelated_text_is_not_forced_into_a_topic(self):
        for message in NOT_UNDERSTOOD:
            with self.subTest(message=message):
                self.assertIsNone(self.match(message).intent)

    def test_confidence_levels(self):
        self.assertEqual(self.match("kütüphane kaçta açılıyor").confidence, "high")
        self.assertEqual(self.match("kütüphane").confidence, "low")
        self.assertEqual(self.match("hava nasıl").confidence, "none")
        self.assertIn(self.match("kulüp etkinlik").confidence, ("medium", "high"))


class ConversationTests(unittest.TestCase):
    def setUp(self):
        self.kb = load_knowledge(DATA_FILE)
        self.bot = Chatbot(self.kb, rng=random.Random(3))

    def test_followup_uses_the_last_topic(self):
        self.bot.reply("kütüphane kaçta açılıyor")
        reply = self.bot.respond("peki hafta sonu?")
        self.assertEqual((reply.kind, reply.intent), ("followup", "library_hours"))
        self.assertIn("10:00–20:00", reply.text)

    def test_followup_in_english(self):
        self.bot.reply("Where can I print?")
        reply = self.bot.respond("and how much?")
        self.assertEqual(reply.kind, "followup")
        self.assertIn("1 TL", reply.text)

    def test_followup_without_context_is_a_fallback(self):
        self.assertEqual(self.bot.respond("peki hafta sonu?").kind, "fallback")

    def test_new_topic_beats_followup(self):
        self.bot.reply("Where can I print?")
        reply = self.bot.respond("how much is parking")
        self.assertEqual(reply.intent, "parking")
        self.assertEqual(reply.kind, "answer")

    def test_long_message_is_not_a_followup(self):
        self.bot.reply("kütüphane kaçta açılıyor")
        reply = self.bot.respond("hafta sonu " + "blah " * 10)
        self.assertNotEqual(reply.kind, "followup")

    def test_ambiguous_message_asks_and_understands_number(self):
        reply = self.bot.respond("kulüp kitap")
        self.assertEqual(reply.kind, "clarify")
        self.assertEqual(len(reply.suggestions), 2)
        picked = self.bot.respond("2")
        self.assertEqual(picked.kind, "answer")
        self.assertIn(picked.intent, ("library_borrow", "clubs"))
        self.assertEqual(picked.intent, self.bot.last_intent)

    def test_ambiguous_message_understands_topic_name(self):
        self.bot.respond("kulüp kitap")
        title = self.kb.get("clubs").title["tr"]
        self.assertEqual(self.bot.respond(title).intent, "clubs")

    def test_clarification_is_dropped_when_user_asks_something_else(self):
        self.bot.respond("kulüp kitap")
        reply = self.bot.respond("yemekhane saat kaçta")
        self.assertEqual(reply.intent, "cafeteria_hours")
        self.assertEqual(self.bot.pending, [])
        self.assertEqual(self.bot.respond("2").kind, "fallback")

    def test_fallback_has_suggestions_and_language(self):
        reply = self.bot.respond("what is the weather")
        self.assertEqual((reply.kind, reply.language), ("fallback", "en"))
        self.assertEqual(len(reply.suggestions), 3)
        self.assertIn(reply.text.split("\n")[0], self.kb.fallback["en"])

    def test_language_switches_between_messages(self):
        self.assertEqual(self.bot.respond("yemekhane saat kaçta").language, "tr")
        self.assertEqual(self.bot.respond("when is the cafeteria open").language, "en")

    def test_state_round_trip(self):
        self.bot.reply("When does the library open?")
        self.bot.reply("kulüp kitap")
        state = self.bot.get_state()
        other = Chatbot(self.kb, rng=random.Random(3))
        other.set_state(state)
        self.assertEqual(other.get_state(), state)
        self.assertEqual(other.respond("1").kind, "answer")

    def test_invalid_state_is_ignored(self):
        for state in (None, "x", [], {"language": "de", "misses": -5, "last": "nope", "pending": ["x", 5]},
                      {"misses": True, "last": 7, "pending": "abc"}):
            with self.subTest(state=state):
                bot = Chatbot(self.kb)
                bot.set_state(state)
                self.assertIsNone(bot.last_intent)
                self.assertEqual((bot.misses_in_a_row, bot.pending, bot.language), (0, [], "tr"))


class EdgeCaseTests(unittest.TestCase):
    def setUp(self):
        self.bot = Chatbot(load_knowledge(DATA_FILE), rng=random.Random(1))

    def test_odd_inputs_never_crash(self):
        for message in ["\x00\x01", "💥🔥", "a" * 20000, "İİİ ıııı", "‮ rtl", " \t\n ", "(((", "[a-z]*", "ß" * 50,
                        "kütüphane" * 500, "ï̇̈" * 10]:
            with self.subTest(message=message[:20]):
                reply = self.bot.respond(message)
                self.assertIsInstance(reply.text, str)
                self.assertTrue(reply.text)

    def test_regex_in_user_text_is_not_executed(self):
        self.assertEqual(self.bot.respond(".*").kind, "fallback")

    def test_reply_keeps_returning_plain_text(self):
        self.assertIsInstance(self.bot.reply("merhaba"), str)

    def test_log_gets_clarify_tag(self):
        calls = []

        class Spy:
            def log(self, *args):
                calls.append(args)
        bot = Chatbot(load_knowledge(DATA_FILE), logger=Spy(), rng=random.Random(1))
        bot.respond("kulüp kitap")
        bot.respond("hava nasıl")
        self.assertEqual([c[2] for c in calls], ["clarify", None])


if __name__ == "__main__":
    unittest.main()
