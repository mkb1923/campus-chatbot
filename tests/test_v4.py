"""V4 tests: structured answers (richtext), campus map page, KB answers parse cleanly."""

import json
import unittest
from pathlib import Path

from src import benchmark, richtext
from src.bot import Chatbot
from src.knowledge import load_knowledge

try:
    from src.webapp import create_app
except ImportError:
    create_app = None

ROOT = Path(__file__).resolve().parent.parent


class RichTextTests(unittest.TestCase):
    def test_blocks(self):
        text = "## Title\n- a\n1. first\n!! careful\n?? Hours | 08:00\n[[Map|/map]]\nplain"
        types = [b["type"] for b in richtext.parse(text)]
        self.assertEqual(types, ["heading", "bullet", "step", "notice", "info", "links", "text"])

    def test_plain_text_unchanged_without_markup(self):
        self.assertEqual(richtext.to_plain("Merhaba, nasıl yardımcı olabilirim?"), "Merhaba, nasıl yardımcı olabilirim?")

    def test_to_plain_is_readable_and_has_no_markers(self):
        out = richtext.to_plain("## Library\n?? Hours | 08:00\n!! Closed on holidays\n[[Campus map|/map]]")
        for marker in ("## ", "?? ", "!! ", "[[", "]]"):
            self.assertNotIn(marker, out)
        self.assertIn("Hours", out)
        self.assertIn("08:00", out)

    def test_link_allowlist(self):
        for bad in ("[[x|/admin]]", "[[x|/api/chat]]", "[[x|//evil.com]]", "[[x|http://evil.com]]", "[[x|javascript:alert(1)]]"):
            blocks = richtext.parse(bad)
            self.assertFalse([b for b in blocks if b["type"] == "links" and b.get("links")], bad)

    def test_html_is_kept_as_text(self):
        blocks = richtext.parse("## <script>alert(1)</script>\n- <img src=x onerror=alert(1)>")
        self.assertEqual(blocks[0]["text"], "<script>alert(1)</script>")  # rendered with textContent only

    def test_every_kb_answer_parses_without_leftover_markers(self):
        data = json.loads((ROOT / "data" / "intents.json").read_text(encoding="utf-8"))
        for intent in data["intents"]:
            for answers in intent["responses"].values():
                for answer in answers:
                    plain = richtext.to_plain(answer)
                    self.assertNotIn("[[", plain, intent["tag"])
                    self.assertNotIn("\n## ", "\n" + plain.replace("\n\n", "\n"), intent["tag"])


KB = load_knowledge(str(ROOT / "data" / "intents.json"))


class NlpV4Tests(unittest.TestCase):
    def bot(self):
        import random
        return Chatbot(KB, rng=random.Random(1))

    def test_elaboration_after_a_topic_repeats_the_topic(self):
        bot = self.bot()
        bot.respond("burs var mı")
        reply = bot.respond("başvuru için ne gerekli")
        self.assertEqual((reply.kind, reply.intent), ("followup", "scholarships"))

    def test_elaboration_needs_a_previous_topic_and_known_words(self):
        self.assertEqual(self.bot().respond("how do I apply?").intent, None)
        bot = self.bot()
        bot.respond("library hours")
        self.assertEqual(bot.respond("what is the price of a helicopter").kind, "fallback")

    def test_polite_opener_does_not_hide_the_question(self):
        self.assertEqual(self.bot().respond("ok and where is the health centre").intent, "health_center")

    def test_generic_word_asks_which_topic(self):
        reply = self.bot().respond("hours")
        self.assertEqual(reply.kind, "clarify")

    def test_four_letter_words_are_not_fixed_by_substitution(self):
        self.assertNotEqual(self.bot().respond("how do I lose weight fast").intent, "lost_found")
        self.assertEqual(self.bot().respond("pakr yeri nerede").intent, "parking")

    def test_generic_single_words_ask_which_topic(self):
        for word in ("kayıt", "card", "belge", "ders", "hours", "form"):
            reply = self.bot().respond(word)
            self.assertEqual(reply.kind, "clarify", word)
            self.assertEqual(len(reply.suggestions), 2, word)

    def test_generic_word_choice_can_be_answered(self):
        bot = self.bot()
        bot.respond("card")
        self.assertEqual(bot.respond("1").intent, "student_id_card")

    def test_specific_questions_are_not_turned_into_clarifications(self):
        self.assertEqual(self.bot().respond("öğrenci kartı kayboldu").kind, "answer")
        self.assertEqual(self.bot().respond("ders kaydı nasıl yapılır").intent, "registration")
        self.assertEqual(self.bot().respond("where to pakr").intent, "parking")

    def test_final_set_floor_and_no_wrong_high_confidence(self):
        report = benchmark.run(KB, benchmark.load_cases(ROOT / "data" / "benchmark_final.json"))
        self.assertEqual(report["wrong_high_confidence"], 0)
        self.assertGreaterEqual(report["accuracy"], 0.92)


@unittest.skipIf(create_app is None, "Flask is not installed")
class MapTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app(secret_key="t", rate_limit=1000).test_client()

    def test_map_page_both_languages_and_labelled_fictional(self):
        tr = self.client.get("/map")
        en = self.client.get("/map?lang=en")
        self.assertEqual((tr.status_code, en.status_code), (200, 200))
        self.assertIn("kurgusal", tr.get_data(as_text=True))
        self.assertIn("fictional", en.get_data(as_text=True))
        self.assertIn('id="mapSvg"', en.get_data(as_text=True))

    def test_map_script_is_external_so_csp_holds(self):
        body = self.client.get("/map").get_data(as_text=True)
        self.assertIn("/static/map.js", body)
        self.assertNotIn("<script>", body)
        res = self.client.get("/static/map.js")
        self.assertEqual(res.status_code, 200)
        res.close()

    def test_chat_links_point_to_existing_pages(self):
        for path in richtext.LINK_PATHS:
            self.assertEqual(self.client.get(path).status_code, 200, path)


if __name__ == "__main__":
    unittest.main()
