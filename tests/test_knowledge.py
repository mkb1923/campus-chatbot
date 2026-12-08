"""Tests for src/knowledge.py: loading and checking intents.json."""

import json
import tempfile
import unittest
from pathlib import Path

from src.knowledge import LANGUAGES, load_knowledge

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "intents.json"


def minimal_data():
    """The smallest valid knowledge base, changed by each test."""
    return {
        "bot_name": "TestBot",
        "fallback": {"tr": ["anlamadım"], "en": ["sorry"]},
        "help_hint": {"tr": "konular: {topics}", "en": "topics: {topics}"},
        "intents": [{
            "tag": "library_hours",
            "title": {"tr": "Kütüphane", "en": "Library"},
            "patterns": ["kütüphane.*saat"],
            "keywords": ["kütüphane"],
            "responses": {"tr": ["08:00-22:00"], "en": ["08:00-22:00"]},
        }],
    }


class KnowledgeFileTests(unittest.TestCase):
    """The real data file must always be valid."""

    def test_real_file_loads(self):
        kb = load_knowledge(DATA_FILE)
        self.assertGreaterEqual(len(kb.intents), 15)

    def test_every_intent_has_answers_in_both_languages(self):
        kb = load_knowledge(DATA_FILE)
        for intent in kb.intents:
            for lang in LANGUAGES:
                self.assertTrue(intent.responses[lang], intent.tag + " " + lang)
                self.assertTrue(intent.title[lang], intent.tag + " " + lang)


class KnowledgeValidationTests(unittest.TestCase):
    """Broken files must give a clear ValueError, not a crash later."""

    def load(self, data, raw_text=None):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "intents.json"
            path.write_text(raw_text if raw_text is not None else json.dumps(data), encoding="utf-8")
            return load_knowledge(path)

    def assert_error(self, data, expected_text, raw_text=None):
        with self.assertRaises(ValueError) as context:
            self.load(data, raw_text)
        self.assertIn(expected_text, str(context.exception))

    def test_minimal_file_is_valid(self):
        kb = self.load(minimal_data())
        self.assertEqual(kb.bot_name, "TestBot")
        self.assertEqual(kb.settings["default_language"], "tr")   # default used

    def test_patterns_and_keywords_are_folded(self):
        intent = self.load(minimal_data()).intents[0]
        self.assertEqual(intent.keywords, ["kutuphane"])
        self.assertEqual(intent.patterns[0].pattern, "kutuphane.*saat")

    def test_missing_file(self):
        with self.assertRaises(ValueError):
            load_knowledge("does/not/exist.json")

    def test_invalid_json(self):
        self.assert_error(None, "not valid JSON", raw_text="{ this is not json")

    def test_missing_fallback(self):
        data = minimal_data()
        del data["fallback"]
        self.assert_error(data, "fallback")

    def test_missing_english_response(self):
        data = minimal_data()
        del data["intents"][0]["responses"]["en"]
        self.assert_error(data, "missing language 'en'")

    def test_bad_regular_expression(self):
        data = minimal_data()
        data["intents"][0]["patterns"] = ["(unclosed"]
        self.assert_error(data, "bad regular expression")

    def test_intent_without_patterns_or_keywords(self):
        data = minimal_data()
        data["intents"][0]["patterns"] = []
        data["intents"][0]["keywords"] = []
        self.assert_error(data, "at least one pattern or keyword")

    def test_duplicate_tags(self):
        data = minimal_data()
        data["intents"].append(dict(data["intents"][0]))
        self.assert_error(data, "duplicate tags: library_hours")

    def test_bad_default_language(self):
        data = minimal_data()
        data["settings"] = {"default_language": "de"}
        self.assert_error(data, "default_language")


if __name__ == "__main__":
    unittest.main()
