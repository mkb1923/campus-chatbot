"""V3 language-engine tests: benchmark runner, regression thresholds and single behaviours."""
import unittest
from pathlib import Path

from src import benchmark
from src.bot import Chatbot
from src.knowledge import load_knowledge

ROOT = Path(__file__).resolve().parent.parent
KB = load_knowledge(ROOT / "data" / "intents.json")


def ask(text, *earlier):
    bot = Chatbot(KB)
    for m in earlier:
        bot.respond(m)
    return bot.respond(text)


class BenchmarkTests(unittest.TestCase):
    def test_report_structure_and_thresholds(self):
        report = benchmark.run(KB)
        for key in ("total", "correct", "accuracy", "by_category", "by_language", "by_intent", "by_confidence",
                    "wrong_high_confidence", "failures"):
            self.assertIn(key, report)
        self.assertGreater(report["total"], 400)
        self.assertGreaterEqual(report["accuracy"], 0.93)          # measured 0.971 when written
        self.assertLessEqual(report["wrong_high_confidence"], 2)
        self.assertEqual(report["total"], report["correct"] + len(report["failures"]))

    def test_heldout_threshold(self):
        report = benchmark.run(KB, benchmark.load_cases(ROOT / "data" / "benchmark_heldout.json"))
        self.assertGreaterEqual(report["accuracy"], 0.8)            # measured 0.878 when written

    def test_judge_accept_and_skip(self):
        reply = ask("kampüs etkinlik takvimi")
        self.assertTrue(benchmark.judge(reply, "clubs", ["events_calendar"]))
        self.assertFalse(benchmark.judge(reply, "clubs"))
        cases = [{"text": "x", "expect": "no_such_tag", "category": "correct", "lang": "en"}]
        self.assertEqual(benchmark.run(KB, cases)["total"], 0)


class BehaviourTests(unittest.TestCase):
    def test_morphology_softening(self):
        self.assertEqual(ask("kulübe nasıl üye olurum").intent, "clubs")

    def test_negation(self):
        self.assertEqual(ask("otopark değil kütüphane saatleri").intent, "library_hours")

    def test_pronoun_is_not_a_typo_of_bank(self):
        self.assertEqual(ask("bana bir şiir yaz").kind, "fallback")

    def test_out_of_domain_english(self):
        self.assertEqual(ask("what is the capital of France").kind, "fallback")

    def test_synonyms_are_used(self):
        self.assertEqual(ask("where can I leave my car").intent, "parking")

    def test_multi_question(self):
        reply = ask("library hours and cafeteria hours")
        self.assertEqual(reply.kind, "multi")
        self.assertTrue({"library_hours", "cafeteria_hours"} <= set(reply.intents))

    def test_new_intents_answer_in_both_languages(self):
        self.assertEqual(ask("burs başvurusu nasıl yapılır").intent, "scholarships")
        self.assertEqual(ask("how do I withdraw from a course").intent, "course_withdrawal")


if __name__ == "__main__":
    unittest.main()
