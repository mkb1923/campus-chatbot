"""Tests for the admin panel, privacy of the chat API and analytics through HTTP (skipped without Flask)."""

import re
import tempfile
import unittest
from pathlib import Path

try:
    from src import auth
    from src.webapp import create_app
except ImportError:                                  # Flask missing
    create_app = None

PASSWORD = "correct horse battery"
ADMIN_GET = ["/admin/", "/admin/categories", "/admin/intents", "/admin/intents/new", "/admin/intents/1", "/admin/preview",
             "/admin/settings", "/admin/import", "/admin/analytics", "/admin/audit", "/admin/account",
             "/admin/export.json", "/admin/analytics.csv?table=daily"]
ADMIN_POST = ["/admin/logout", "/admin/categories", "/admin/intents/save", "/admin/intents/1/delete", "/admin/preview",
              "/admin/settings", "/admin/import", "/admin/analytics/clear", "/admin/account"]


@unittest.skipIf(create_app is None, "Flask is not installed")
class AdminTests(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch

        from demo import HOST, seed
        hosts=patch.dict("os.environ",CAMPUS_SOURCE_HOSTS=HOST)
        hosts.start()
        self.addCleanup(hosts.stop)
        self.dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.dir.name) / "t.db"
        self.app = create_app(secret_key="s", rate_limit=1000, db_path=self.db_path)
        with self.app.app_context():
            self.conn = self.app.config["GET_DB"]()
            auth.create_admin(self.conn, "admin1", PASSWORD)
        with self.app.app_context():
            seed(self.app.config["GET_DB"]())
        self.client = self.app.test_client()

    def tearDown(self):
        self.dir.cleanup()

    def login(self, client=None, password=PASSWORD):
        client = client or self.client
        page = client.get("/admin/login")
        token = re.search(r'name="login_token" value="([^"]+)"', page.text).group(1)
        return client.post("/admin/login", data={"username": "admin1", "password": password, "login_token": token})

    def csrf(self, path="/admin/"):
        return re.search(r'name="csrf_token" value="([^"]+)"', self.client.get(path).text).group(1)

    def chat(self, message, **extra):
        return self.client.post("/api/chat", json={"message": message, "language": "tr", **extra})

    # ---- authentication and authorization
    def test_every_admin_page_requires_login(self):
        for path in ADMIN_GET:
            response = self.client.get(path)
            self.assertIn(response.status_code, (302, 401), path)
            self.assertNotIn("Dashboard", response.text)
        for path in ADMIN_POST:
            self.assertEqual(self.client.post(path, data={}).status_code, 401, path)

    def test_login_logout(self):
        self.assertEqual(self.login().status_code, 302)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        token = self.csrf()
        self.assertEqual(self.client.post("/admin/logout", data={"csrf_token": token}).status_code, 302)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_wrong_password_and_forged_login_form(self):
        self.assertEqual(self.login(password="wrong password!!").status_code, 401)
        self.assertEqual(self.client.post("/admin/login", data={"username": "admin1", "password": PASSWORD}).status_code, 400)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_login_is_rate_limited(self):
        codes = [self.login(password="wrong password!!").status_code for _ in range(12)]
        self.assertIn(429, codes)

    def test_cookie_flags(self):
        response = self.login()
        cookie = "; ".join(response.headers.getlist("Set-Cookie"))
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertIn("Path=/admin", cookie)

    def test_open_redirect_is_blocked(self):
        page = self.client.get("/admin/login?next=//evil.example")
        token = re.search(r'name="login_token" value="([^"]+)"', page.text).group(1)
        response = self.client.post("/admin/login", data={"username": "admin1", "password": PASSWORD,
                                                          "login_token": token, "next": "//evil.example"})
        self.assertEqual(response.headers["Location"], "/admin/")

    def test_csrf_required_on_every_post(self):
        self.login()
        for path in ADMIN_POST:
            response = self.client.post(path, data={})
            self.assertEqual(response.status_code, 403, path)
        self.assertEqual(self.client.post("/admin/analytics/clear", data={"csrf_token": "forged"}).status_code, 403)

    def test_all_admin_pages_render_when_signed_in(self):
        self.login()
        for path in ADMIN_GET:
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_security_headers(self):
        response = self.client.get("/admin/login")
        self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertNotIn("<script>", response.text.replace('<script src', ''))

    # ---- knowledge CRUD reaches the chatbot
    def save(self, **overrides):
        form = {"csrf_token": self.csrf("/admin/intents/new"), "intent_id": "", "fu_count": "0", "tag": "bikes",
                "title_tr": "Bisiklet", "title_en": "Bikes", "enabled": "on", "patterns": "bisiklet\\w*\nbicycle",
                "keywords": "", "resp_tr": "Demo bisiklet parkı A kapısında.", "resp_en": "Demo bike racks at Gate A.",
                "ex_tr": "bisiklet nerede", "ex_en": "where are the bicycle racks", "action": "save"}
        form.update(overrides)
        return self.client.post("/admin/intents/save", data=form)

    def test_create_edit_delete_intent_cannot_publish_without_review(self):
        self.login()
        response = self.save()
        self.assertEqual(response.status_code, 302)
        new_id = response.headers["Location"].split("/intents/")[1].split("?")[0]
        self.assertNotIn("A kapısında", self.chat("bisiklet nerede").get_json()["reply"]["text"])
        self.save(intent_id=new_id, resp_tr="Güncel demo cevap.")
        self.assertNotIn("Güncel demo", self.chat("bisiklet nerede").get_json()["reply"]["text"])
        self.client.post("/admin/intents/%s/delete" % new_id, data={"csrf_token": self.csrf(), "confirm": "yes"})
        self.assertNotIn("Güncel demo", self.chat("bisiklet nerede").get_json()["reply"]["text"])

    def test_delete_requires_confirmation(self):
        self.login()
        self.client.post("/admin/intents/2/delete", data={"csrf_token": self.csrf()})
        self.assertEqual(self.client.get("/admin/intents/2").status_code, 200)

    def test_invalid_intent_not_saved_and_shows_errors(self):
        self.login()
        response = self.save(patterns="(a+)+$", tag="slow")
        self.assertEqual(response.status_code, 422)
        self.assertNotIn("slow", self.client.get("/admin/intents?q=slow").text.split("<tbody>")[1].split("</tbody>")[0].replace("No intents match", ""))

    def test_preview_does_not_publish(self):
        self.login()
        response = self.save(action="preview", test_question="where are the bicycle racks")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Gate A", response.text)
        self.assertNotIn("Gate A", self.chat("where are the bicycle racks").get_json()["reply"]["text"])

    def test_settings_change_reaches_chat(self):
        self.login()
        form = {"csrf_token": self.csrf("/admin/settings"), "bot_name": "TestBot", "default_language": "tr", "min_score": "1",
                "fallbacks_before_help": "2", "typo_tolerance": "on", "demo_data": "on",
                "fallback_tr": "Özel yedek cevap.", "fallback_en": "Custom fallback.", "hint_tr": "ipucu", "hint_en": "hint"}
        self.assertEqual(self.client.post("/admin/settings", data=form).status_code, 302)
        self.assertEqual(self.chat("qwxz plmk vbnt").get_json()["reply"]["reason"], "redirect")
        self.assertEqual(self.client.get("/api/config").get_json()["bot_name"], "TestBot")

    def test_category_crud(self):
        self.login()
        token = self.csrf("/admin/categories")
        self.assertEqual(self.client.post("/admin/categories", data={
            "csrf_token": token, "op": "create", "slug": "housing", "title_tr": "Barınma", "title_en": "Housing", "icon": "map"}).status_code, 302)
        self.assertIn("Housing", self.client.get("/admin/categories").text)
        bad = self.client.post("/admin/categories", data={"csrf_token": token, "op": "create", "slug": "Bad Slug!", "title_tr": "x", "title_en": "x", "icon": "map"})
        self.assertEqual(bad.status_code, 422)

    def test_import_export_round_trip(self):
        self.login()
        exported = self.client.get("/admin/export.json")
        self.assertEqual(exported.status_code, 200)
        self.assertIn("attachment", exported.headers["Content-Disposition"])
        import io
        data = {"csrf_token": self.csrf("/admin/import"), "action": "import", "confirm": "yes",
                "file": (io.BytesIO(exported.data), "kb.json")}
        self.assertEqual(self.client.post("/admin/import", data=data, content_type="multipart/form-data").status_code, 200)
        bad = {"csrf_token": self.csrf("/admin/import"), "action": "import", "confirm": "yes", "file": (io.BytesIO(b"{not json"), "x.json")}
        self.assertIn("not a valid", self.client.post("/admin/import", data=bad, content_type="multipart/form-data").text)
        self.assertGreater(len(self.client.get("/admin/export.json").get_json()["intents"]), 20)

    def test_xss_in_admin_pages_is_escaped(self):
        self.login()
        self.save(tag="xss_test", title_en="<script>alert(1)</script>", title_tr="<img src=x onerror=alert(1)>",
                  patterns="xsstest", ex_tr="xsstest", ex_en="", resp_tr="<b>x</b>", resp_en="<b>y</b>")
        page = self.client.get("/admin/intents?q=xss_test").text
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertNotIn("<img src=x", page)
        self.assertIn("&lt;script&gt;", page)

    def test_sql_injection_in_filters(self):
        self.login()
        for q in ("' OR 1=1 --", "%", "_", "'; DROP TABLE intents; --"):
            self.assertEqual(self.client.get("/admin/intents", query_string={"q": q}).status_code, 200)
        self.assertEqual(self.client.get("/admin/audit", query_string={"action": "x' OR '1'='1"}).status_code, 200)
        self.assertEqual(self.client.get("/admin/analytics", query_string={"start": "2020-01-01'; --"}).status_code, 200)
        self.assertGreater(len(self.client.get("/admin/export.json").get_json()["intents"]), 20)

    def test_audit_trail_records_changes(self):
        self.login()
        self.save()
        page = self.client.get("/admin/audit").text
        self.assertIn("intent_create", page)
        self.assertIn("login", page)

    def test_password_change(self):
        self.login()
        token = self.csrf("/admin/account")
        weak = self.client.post("/admin/account", data={"csrf_token": token, "current_password": PASSWORD, "new_password": "short", "repeat_password": "short"})
        self.assertEqual(weak.status_code, 422)
        wrong = self.client.post("/admin/account", data={"csrf_token": token, "current_password": "nope nope nope", "new_password": "another long passphrase", "repeat_password": "another long passphrase"})
        self.assertEqual(wrong.status_code, 422)
        good = self.client.post("/admin/account", data={"csrf_token": token, "current_password": PASSWORD, "new_password": "another long passphrase", "repeat_password": "another long passphrase"})
        self.assertEqual(good.status_code, 302)
        other = self.app.test_client()
        self.assertEqual(self.login(other, PASSWORD).status_code, 401)
        self.assertEqual(self.login(other, "another long passphrase").status_code, 302)

    # ---- analytics through HTTP and privacy
    def test_analytics_counts_real_chats_and_feedback(self):
        self.login()
        self.assertIn("No data in this range", self.client.get("/admin/analytics").text)
        first = self.chat("kütüphane saatleri nedir").get_json()
        self.chat("qwxz plmk vbnt")
        self.client.post("/api/feedback", json={"token": first["feedback_token"], "rating": 1})
        page = self.client.get("/admin/analytics").text
        self.assertIn("<b>2</b><span>questions", page)
        self.assertIn("50.0%", page)
        self.assertIn("100%", page)
        csv = self.client.get("/admin/analytics.csv?table=topics")
        self.assertIn("library_hours,1", csv.text)

    def test_feedback_token_cannot_be_forged(self):
        self.assertEqual(self.client.post("/api/feedback", json={"token": "forged", "rating": 1}).status_code, 400)
        first = self.chat("merhaba").get_json()
        self.assertEqual(self.client.post("/api/feedback", json={"token": first["feedback_token"], "rating": 9}).status_code, 400)

    def test_message_text_never_reaches_database_file(self):
        secret = "zebramarker-ogrenci-5551234"
        self.chat(secret)
        self.chat("kütüphane " + secret)
        from src.db import connect
        conn = connect(self.db_path)
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        conn.close()
        blob = b"".join(p.read_bytes() for p in Path(self.dir.name).glob("t.db*"))
        self.assertNotIn(secret.encode(), blob)

    def test_conversations_are_isolated_by_state_token(self):
        a, b = self.app.test_client(), self.app.test_client()
        first = a.post("/api/chat", json={"message": "kütüphane kaçta açılıyor", "language": "tr", "state": ""}).get_json()
        own = a.post("/api/chat", json={"message": "hafta sonu?", "language": "tr", "state": first["state"]}).get_json()
        self.assertEqual(own["reply"]["kind"], "followup")
        # another browser (no state) and a conversation with an empty state never see that context
        other = b.post("/api/chat", json={"message": "hafta sonu?", "language": "tr", "state": ""}).get_json()
        self.assertEqual(other["reply"]["kind"], "fallback")
        again = a.post("/api/chat", json={"message": "hafta sonu?", "language": "tr", "state": ""}).get_json()
        self.assertEqual(again["reply"]["kind"], "fallback")
        # an altered token is ignored instead of being trusted
        tampered = first["state"][:-3] + ("AAA" if not first["state"].endswith("AAA") else "BBB")
        forged = b.post("/api/chat", json={"message": "hafta sonu?", "language": "tr", "state": tampered}).get_json()
        self.assertEqual(forged["reply"]["kind"], "fallback")

    def test_chat_api_accepts_garbage(self):
        for body in ({}, {"message": 5}, {"message": "x" * 301}, {"message": "ok", "state": 7}, {"message": "ok", "language": "zz"}):
            self.assertIn(self.client.post("/api/chat", json=body).status_code, (200, 400, 422))
        self.assertEqual(self.client.post("/api/chat", data="notjson", content_type="text/plain").status_code, 400)


if __name__ == "__main__":
    unittest.main()
