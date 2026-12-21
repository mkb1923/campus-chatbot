"""Tests for src/matcher.py, using the real data/intents.json."""

import unittest
from pathlib import Path

from src.knowledge import load_knowledge
from src.matcher import find_best_intent, keyword_found

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "intents.json"

# (message, expected intent tag). None means: the bot should NOT understand it.
CASES = [
    # Turkish
    ("Merhaba", "greeting"),
    ("KÜTÜPHANE kaçta açılıyor?", "library_hours"),
    ("kutuphane kaca kadar acik", "library_hours"),          # no Turkish letters
    ("merhaba, kütüphane kaçta açılıyor?", "library_hours"),  # greeting + question
    ("kitap ödünç almak istiyorum", "library_borrow"),
    ("yemekhane saat kaçta", "cafeteria_hours"),
    ("bugün yemekte ne var", "cafeteria_menu"),
    ("ring servisi kaçta kalkıyor", "shuttle"),
    ("kampüse nasıl gidilir", "shuttle"),
    ("wifi çalışmıyor", "wifi"),
    ("öğrenci belgesi nasıl alırım", "student_affairs"),
    ("ders kaydı ne zaman", "registration"),
    ("final sınavı nerede", "exams"),
    ("başım ağrıyor", "health_center"),
    ("çıktı nereden alırım", "printing"),
    ("telefonumu kaybettim", "lost_found"),
    ("otopark var mı", "parking"),
    ("kulüplere nasıl katılırım", "clubs"),
    ("acil durum", "security"),
    ("teşekkürler", "thanks"),
    ("görüşürüz", "goodbye"),
    ("yardım", "help"),
    ("sen kimsin", "bot_identity"),
    # English
    ("When does the library open?", "library_hours"),
    ("how much is lunch", "cafeteria_menu"),
    ("where is my exam room", "exams"),
    ("gym hours", "sports_center"),
    ("I lost my wallet", "lost_found"),
    ("what can you do", "help"),
    # Not about the campus
    ("hava nasıl", None),
    ("asdf qwerty", None),
    ("", None),
]


class MatcherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = load_knowledge(DATA_FILE)

    def test_cases(self):
        for message, expected in CASES:
            with self.subTest(message=message):
                result = find_best_intent(message, self.kb.intents, self.kb.settings["min_score"])
                tag = result.intent.tag if result.intent else None
                self.assertEqual(tag, expected)

    def test_pattern_scores_more_than_single_keyword(self):
        full_question = find_best_intent("kütüphane kaçta açılıyor", self.kb.intents)
        keyword_only = find_best_intent("kütüphane", self.kb.intents)
        self.assertGreater(full_question.score, keyword_only.score)
        self.assertEqual(keyword_only.intent.tag, "library_hours")

    def test_high_min_score_turns_weak_match_into_fallback(self):
        result = find_best_intent("kütüphane", self.kb.intents, min_score=10)
        self.assertIsNone(result.intent)


class KeywordTests(unittest.TestCase):
    def test_exact_word(self):
        self.assertTrue(keyword_found("gym", ["the", "gym"], "the gym"))

    def test_turkish_suffix_is_accepted_for_long_keywords(self):
        self.assertTrue(keyword_found("kutuphane", ["kutuphanede"], "kutuphanede"))

    def test_short_keyword_needs_whole_word(self):
        # "ring" (shuttle) must not match "bring"... and "ac" must not match "acil".
        self.assertFalse(keyword_found("ac", ["acil"], "acil"))
        self.assertTrue(keyword_found("ring", ["ring"], "ring"))

    def test_keyword_must_be_at_start_of_word(self):
        self.assertFalse(keyword_found("ring", ["bring"], "bring"))

    def test_multi_word_keyword(self):
        text = "ogrenci isleri nerede"
        self.assertTrue(keyword_found("ogrenci isleri", text.split(), text))
        self.assertFalse(keyword_found("ogrenci isleri", ["ogrenci"], "ogrenci"))


if __name__ == "__main__":
    unittest.main()
