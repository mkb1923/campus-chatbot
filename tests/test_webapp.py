"""Tests for the Flask web interface (skipped when Flask is not installed)."""

import json
import tempfile
import unittest
from pathlib import Path

try:
    from src.webapp import MAX_MESSAGE_CHARS, RateLimiter, clean_message, create_app
except ImportError:                                  # Flask missing
    create_app = None


@unittest.skipIf(create_app is None, "Flask is not installed")
class WebTests(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch

        from demo import HOST, seed
        hosts=patch.dict("os.environ",CAMPUS_SOURCE_HOSTS=HOST)
        hosts.start()
        self.addCleanup(hosts.stop)
        self.dir = tempfile.TemporaryDirectory()
        self.log = Path(self.dir.name) / "web.jsonl"
        self.app = create_app(log_path=self.log, secret_key="test-secret", rate_limit=1000)
        with self.app.app_context():
            seed(self.app.config["GET_DB"]())
        self.client = self.app.test_client()

    def tearDown(self):
        self.dir.cleanup()

    def chat(self, message, **extra):
        return self.client.post("/api/chat", json=dict(message=message, **extra))

    def test_pages_and_assets(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"<textarea", page.data)
        for path in ("/static/app.js", "/static/app.css", "/healthz", "/api/config"):
            with self.client.get(path) as response:
                self.assertEqual(response.status_code, 200, path)

    def test_config_has_suggestions_and_topics_in_both_languages(self):
        config = self.client.get("/api/config").get_json()
        self.assertEqual(config["max_chars"], MAX_MESSAGE_CHARS)
        for lang in ("tr", "en"):
            self.assertGreaterEqual(len(config["suggestions"][lang]), 3)
        self.assertGreaterEqual(len(config["topics"]), 10)
        self.assertNotIn("greeting", [t["tag"] for t in config["topics"]])

    def test_turkish_and_english_answers(self):
        tr = self.chat("kütüphane kaçta açılıyor").get_json()["reply"]
        self.assertEqual((tr["intent"], tr["language"]), ("library_hours", "tr"))
        en = self.chat("Where is the health centre?").get_json()["reply"]
        self.assertEqual((en["intent"], en["language"]), ("health_center", "en"))
        self.assertIn("Health centre", en["text"])  # V4: structured answer

    def test_typos_work_through_the_api(self):
        self.assertEqual(self.chat("kütüpane kaçta").get_json()["reply"]["intent"], "library_hours")

    def test_follow_up_uses_cookie_state(self):
        self.chat("Where can I print?")
        reply = self.chat("and the price?").get_json()["reply"]
        self.assertEqual(reply["kind"], "followup")
        self.assertIn("1 TL", reply["text"])

    def test_separate_browsers_have_separate_state(self):
        self.chat("Where can I print?")
        other = self.app.test_client()
        reply = other.post("/api/chat", json={"message": "and the price?"}).get_json()["reply"]
        self.assertEqual(reply["kind"], "fallback")

    def test_reset_forgets_the_conversation(self):
        self.chat("Where can I print?")
        self.assertEqual(self.client.post("/api/reset").status_code, 200)
        self.assertEqual(self.chat("and the price?").get_json()["reply"]["kind"], "fallback")

    def test_initial_language_hint(self):
        reply = self.chat("ok", language="en").get_json()["reply"]
        self.assertEqual(reply["language"], "en")

    def test_input_validation(self):
        cases = [
            ({"message": ""}, "empty_message"), ({"message": "  \n\t "}, "empty_message"),
            ({"message": "x" * (MAX_MESSAGE_CHARS + 1)}, "message_too_long"),
            ({"message": 5}, "invalid_message"), ({"message": None}, "invalid_message"),
            ({"message": ["a"]}, "invalid_message"), ({}, "invalid_message"),
        ]
        for body, code in cases:
            with self.subTest(body=str(body)[:30]):
                response = self.client.post("/api/chat", json=body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()["error"], code)
        self.assertEqual(self.chat("x" * MAX_MESSAGE_CHARS).status_code, 200)

    def test_bad_request_formats(self):
        post = self.client.post
        self.assertEqual(post("/api/chat", data="hello", content_type="text/plain").status_code, 400)
        self.assertEqual(post("/api/chat", data="{bad", content_type="application/json").status_code, 400)
        self.assertEqual(post("/api/chat", data="[1]", content_type="application/json").status_code, 400)
        self.assertEqual(post("/api/chat", data=b"x" * 10000, content_type="application/json").status_code, 413)
        self.assertEqual(self.client.get("/api/chat").status_code, 405)
        self.assertEqual(self.client.get("/api/missing").status_code, 404)

    def test_control_characters_are_cleaned(self):
        self.assertEqual(clean_message("a\x00b\x07c"), ("a b c", None))
        self.assertEqual(self.chat("\x00\x00").status_code, 400)

    def test_cross_origin_post_is_refused(self):
        response = self.client.post("/api/chat", json={"message": "merhaba"}, headers={"Origin": "https://evil.example"})
        self.assertEqual(response.status_code, 403)
        ok = self.client.post("/api/chat", json={"message": "merhaba"}, headers={"Origin": "http://localhost"})
        self.assertEqual(ok.status_code, 200)

    def test_security_headers_and_cookie_flags(self):
        response = self.chat("merhaba")
        headers = response.headers
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertEqual(headers["Cache-Control"], "no-store")
        cookie = headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)

    def test_page_has_no_inline_scripts_or_external_resources(self):
        html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("http://", html.replace("http://www.w3.org", ""))
        self.assertNotIn("https://", html)
        self.assertNotRegex(html, r"<script(?![^>]*\bsrc=)")
        self.assertNotRegex(html, r"\son\w+=")

    def test_user_text_is_returned_only_as_json(self):
        reply = self.chat("<script>alert(1)</script>").get_json()["reply"]
        self.assertNotIn("<script>", reply["text"])

    def test_errors_do_not_leak_internals(self):
        app = create_app(log_path=None, secret_key="x")
        app.config["PROPAGATE_EXCEPTIONS"] = False

        @app.get("/boom")
        def boom():
            raise RuntimeError("secret path /home/user/x")
        response = app.test_client().get("/boom")
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("secret", body)
        self.assertNotIn("/home", body)
        self.assertNotIn("Traceback", body)

    def test_log_is_written_redacted_and_not_served(self):
        self.chat("numaram 2300012345 ve kütüphane kaçta")
        text = self.log.read_text(encoding="utf-8")
        self.assertNotIn("2300012345", text)
        self.assertEqual(json.loads(text.splitlines()[0])["intent"], "library_hours")
        for path in ("/logs/web.jsonl", "/static/../logs/web.jsonl", "/data/intents.json", "/src/webapp.py",
                     "/.git/config"):
            self.assertEqual(self.client.get(path).status_code, 404, path)

    def test_no_log_mode(self):
        app = create_app(log_path=None, secret_key="x")
        self.assertEqual(app.test_client().post("/api/chat", json={"message": "merhaba"}).status_code, 200)

    def test_rate_limit(self):
        app = create_app(log_path=None, secret_key="x", rate_limit=3)
        client = app.test_client()
        codes = [client.post("/api/chat", json={"message": "merhaba"}).status_code for _ in range(5)]
        self.assertEqual(codes, [200, 200, 200, 429, 429])
        self.assertIn("Retry-After", client.post("/api/chat", json={"message": "x"}).headers)

    def test_rate_limiter_window(self):
        limiter = RateLimiter(limit=2, window=10)
        self.assertEqual(limiter.check("a", now=0), 0)
        self.assertEqual(limiter.check("a", now=1), 0)
        self.assertGreater(limiter.check("a", now=2), 0)
        self.assertEqual(limiter.check("b", now=2), 0)          # other clients are independent
        self.assertEqual(limiter.check("a", now=11), 0)         # window has passed


if __name__ == "__main__":
    unittest.main()
