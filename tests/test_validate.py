"""Tests for the knowledge-base validation (src/validate.py)."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from src.knowledge import load_knowledge
from src.validate import validate_knowledge

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "intents.json"


def kb_from(data):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "k.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return load_knowledge(path)


def small_data():
    def intent(tag, pattern, keyword, example):
        return {"tag": tag, "title": {"tr": tag, "en": tag},
                "patterns": [pattern], "keywords": [keyword],
                "examples": {"tr": [example], "en": []},
                "responses": {"tr": ["a"], "en": ["a"]}}
    return {
        "fallback": {"tr": ["?"], "en": ["?"]}, "help_hint": {"tr": "h", "en": "h"},
        "intents": [intent("alpha", "alfa.*saat", "alfa", "alfa saat kaç"),
                    intent("beta", "beta.*saat", "beta", "beta saat kaç")],
    }


class RealKnowledgeBaseTests(unittest.TestCase):
    def test_shipped_knowledge_base_is_clean(self):
        errors, warnings = validate_knowledge(load_knowledge(DATA_FILE))
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_every_intent_has_examples(self):
        for intent in load_knowledge(DATA_FILE).intents:
            self.assertTrue(intent.examples["tr"] or intent.examples["en"], intent.tag)


class ProblemDetectionTests(unittest.TestCase):
    def test_small_valid_data_passes(self):
        errors, warnings = validate_knowledge(kb_from(small_data()))
        self.assertEqual((errors, warnings), ([], []))

    def test_pattern_matching_empty_text_is_an_error(self):
        data = small_data()
        data["intents"][0]["patterns"] = ["(alfa)?"]
        errors, _ = validate_knowledge(kb_from(data))
        self.assertTrue(any("empty message" in e for e in errors), errors)

    def test_unreachable_intent_is_an_error(self):
        data = small_data()
        data["intents"][1]["examples"]["tr"] = ["alfa saat kaç"]       # belongs to alpha
        errors, warnings = validate_knowledge(kb_from(data))
        self.assertTrue(any(e.startswith("beta: unreachable") for e in errors), errors)
        self.assertTrue(any("answered by 'alpha'" in w for w in warnings), warnings)

    def test_intent_without_examples_is_a_warning(self):
        data = small_data()
        data["intents"][1]["examples"] = {"tr": [], "en": []}
        errors, warnings = validate_knowledge(kb_from(data))
        self.assertEqual(errors, [])
        self.assertTrue(any("no example questions" in w for w in warnings))

    def test_shared_keyword_and_pattern_are_reported(self):
        data = small_data()
        data["intents"][1]["keywords"] = ["alfa"]
        data["intents"][1]["patterns"] = ["alfa.*saat"]
        _, warnings = validate_knowledge(kb_from(data))
        self.assertTrue(any("keyword 'alfa'" in w for w in warnings), warnings)
        self.assertTrue(any("pattern 'alfa.*saat'" in w for w in warnings), warnings)

    def test_pattern_overlapping_other_example_is_reported(self):
        data = small_data()
        data["intents"][0]["patterns"] = ["saat"]                       # too broad
        _, warnings = validate_knowledge(kb_from(data))
        self.assertTrue(any("alpha: a pattern also matches beta's example" in w for w in warnings), warnings)

    def test_tie_is_reported(self):
        data = small_data()
        data["intents"][1]["keywords"] = ["alfa"]
        data["intents"][1]["patterns"] = ["alfa.*saat"]
        data["intents"][1]["examples"]["tr"] = ["alfa saat kaç"]
        _, warnings = validate_knowledge(kb_from(data))
        self.assertTrue(any("ties with" in w for w in warnings), warnings)


class LoaderRobustnessTests(unittest.TestCase):
    def test_bad_followups_and_examples_are_rejected(self):
        for change in (
            lambda d: d["intents"][0].update(examples=["x"]),
            lambda d: d["intents"][0].update(examples={"tr": [1], "en": []}),
            lambda d: d["intents"][0].update(followups="x"),
            lambda d: d["intents"][0].update(followups=[{"patterns": ["("], "responses": {"tr": ["a"], "en": ["a"]}}]),
            lambda d: d["intents"][0].update(followups=[{"patterns": ["a"], "responses": {"tr": ["a"]}}]),
            lambda d: d["intents"][0].update(patterns=[5]),
        ):
            data = copy.deepcopy(small_data())
            change(data)
            with self.subTest(change=change), self.assertRaises(ValueError):
                kb_from(data)


if __name__ == "__main__":
    unittest.main()
