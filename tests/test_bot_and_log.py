"""Tests for src/bot.py and src/conversation_log.py."""

import json
import random
import tempfile
import unittest
from pathlib import Path

from src.bot import Chatbot
from src.conversation_log import ConversationLogger, log_statistics, read_log, redact
from src.knowledge import load_knowledge

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "intents.json"


class ChatbotTests(unittest.TestCase):
    def setUp(self):
        self.kb = load_knowledge(DATA_FILE)
        # A seeded random generator makes the chosen answers repeatable.
        self.bot = Chatbot(self.kb, logger=None, rng=random.Random(42))

    def test_answer_comes_from_the_intent(self):
        answer = self.bot.reply("kütüphane kaçta açılıyor?")
        self.assertIn(answer, self.kb.get("library_hours").responses["tr"])

    def test_answers_in_english_for_english_question(self):
        answer = self.bot.reply("When does the library open?")
        self.assertIn(answer, self.kb.get("library_hours").responses["en"])
        self.assertEqual(self.bot.language, "en")

    def test_unknown_question_gets_fallback(self):
        answer = self.bot.reply("hava nasıl olacak")
        self.assertIn(answer, self.kb.fallback["tr"])

    def test_topics_are_shown_after_repeated_misses(self):
        first = self.bot.reply("hava nasıl olacak")
        second = self.bot.reply("dolar kaç lira")
        self.assertNotIn("Kütüphane çalışma saatleri", first)
        self.assertIn("Kütüphane çalışma saatleri", second)

    def test_miss_counter_resets_after_a_good_answer(self):
        self.bot.reply("hava nasıl olacak")
        self.bot.reply("yemekhane kaçta açık")
        self.assertEqual(self.bot.misses_in_a_row, 0)

    def test_help_lists_topics_and_fills_placeholders(self):
        answer = self.bot.reply("yardım")
        self.assertIn("Kütüphane çalışma saatleri", answer)
        self.assertNotIn("{topics}", answer)
        self.assertNotIn("Yardım", answer.split("\n", 1)[1])   # help does not list itself

    def test_bot_name_placeholder(self):
        self.assertIn("KampüsBot", self.bot.reply("sen kimsin"))

    def test_empty_message(self):
        self.assertEqual(self.bot.reply("   "), "...")

    def test_exit_words(self):
        for word in ["çıkış", "CIKIS", "exit", "quit"]:
            self.assertTrue(Chatbot.is_exit(word), word)
        self.assertFalse(Chatbot.is_exit("kütüphane"))


class ConversationLogTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "logs" / "log.jsonl"

    def tearDown(self):
        self.folder.cleanup()

    def test_each_turn_is_one_json_line(self):
        kb = load_knowledge(DATA_FILE)
        bot = Chatbot(kb, logger=ConversationLogger(self.path, "s1"), rng=random.Random(1))
        bot.reply("kütüphane kaçta açılıyor")
        bot.reply("hava nasıl")
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        first, second = json.loads(lines[0]), json.loads(lines[1])
        self.assertEqual(first["intent"], "library_hours")
        self.assertEqual(first["user"], "kütüphane kaçta açılıyor")   # Turkish letters kept
        self.assertEqual(second["intent"], "fallback")

    def test_personal_data_is_redacted(self):
        self.assertEqual(redact("numaram 2300012345"), "numaram [number]")
        self.assertEqual(redact("mail: ali.veli@st.example.edu"), "mail: [e-mail]")
        self.assertEqual(redact("B Blok 2. kat, saat 14:30"), "B Blok 2. kat, saat 14:30")

    def test_read_log_skips_broken_lines(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text('{"intent": "wifi"}\nnot json\n\n{"intent": "fallback"}\n', encoding="utf-8")
        self.assertEqual(len(read_log(self.path)), 2)

    def test_read_missing_log(self):
        self.assertEqual(read_log(self.path), [])

    def test_statistics(self):
        entries = [
            {"session": "a", "intent": "wifi", "language": "tr", "user": "wifi"},
            {"session": "a", "intent": "wifi", "language": "tr", "user": "eduroam"},
            {"session": "b", "intent": "fallback", "language": "en", "user": "Weather?"},
            {"session": "b", "intent": "fallback", "language": "en", "user": "weather?"},
        ]
        stats = log_statistics(entries)
        self.assertEqual(stats["messages"], 4)
        self.assertEqual(stats["sessions"], 2)
        self.assertAlmostEqual(stats["fallback_rate"], 0.5)
        self.assertEqual(stats["top_intents"], [("wifi", 2)])
        self.assertEqual(stats["top_unanswered"], [("weather?", 2)])

    def test_statistics_of_empty_log(self):
        self.assertEqual(log_statistics([])["fallback_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
