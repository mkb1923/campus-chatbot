"""V3: roles, server-side authorization, KB history / rollback, backup / restore, quality dashboard,
campus modules, tickets, public pages, migration and the Turkish/English admin interface."""

import io
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

try:
    from src import admin_i18n, auth, backup, campus, db, kbstore, quality
    from src.roles import PERMISSIONS, ROLES, can
    from src.webapp import create_app
except ImportError:                                  # Flask missing
    create_app = None

PASSWORD = "correct horse battery"
ROOT = Path(__file__).resolve().parent.parent

# (method, path, permission needed or None for "any signed-in admin")
ROUTES = [
    ("GET", "/admin/", None), ("GET", "/admin/account", None),
    ("GET", "/admin/intents", "kb.edit"), ("GET", "/admin/categories", "kb.edit"), ("GET", "/admin/preview", "kb.edit"),
    ("GET", "/admin/settings", "kb.edit"), ("GET", "/admin/import", "kb.edit"), ("GET", "/admin/export.json", "kb.edit"),
    ("POST", "/admin/intents/save", "kb.edit"), ("POST", "/admin/intents/1/delete", "kb.edit"),
    ("POST", "/admin/categories", "kb.edit"), ("POST", "/admin/settings", "kb.edit"), ("POST", "/admin/import", "kb.edit"),
    ("GET", "/admin/versions", "kb.history"), ("POST", "/admin/versions/1/rollback", "kb.rollback"),
    ("GET", "/admin/analytics", "analytics.view"), ("GET", "/admin/analytics.csv?table=daily", "analytics.view"),
    ("POST", "/admin/analytics/clear", "analytics.clear"),
    ("GET", "/admin/quality", "quality.view"), ("POST", "/admin/quality", "quality.run"),
    ("GET", "/admin/announcements", "modules.edit"), ("POST", "/admin/announcements", "modules.edit"),
    ("GET", "/admin/calendar", "modules.edit"), ("GET", "/admin/events", "modules.edit"), ("GET", "/admin/faq", "modules.edit"),
    ("GET", "/admin/tickets", "tickets.manage"), ("POST", "/admin/tickets/1", "tickets.manage"),
    ("GET", "/admin/users", "users.manage"), ("POST", "/admin/users", "users.manage"),
    ("GET", "/admin/audit", "audit.view"),
    ("GET", "/admin/backup", "backup.manage"), ("POST", "/admin/backup/download", "backup.manage"),
    ("POST", "/admin/backup/restore", "backup.manage"),
]


@unittest.skipIf(create_app is None, "Flask is not installed")
class V3Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.dir.name) / "t.db"
        self.app = create_app(secret_key="s", rate_limit=1000, db_path=self.db_path)
        with self.app.app_context():
            conn = self.app.config["GET_DB"]()
            for name, role in (("boss", "super_admin"), ("eddie", "editor"), ("ana", "analyst")):
                auth.create_admin(conn, name, PASSWORD, role)
        self.client = self.app.test_client()

    def tearDown(self):
        self.dir.cleanup()

    def login(self, name="boss", client=None):
        client = client or self.client
        page = client.get("/admin/login")
        token = re.search(r'name="login_token" value="([^"]+)"', page.text).group(1)
        return client.post("/admin/login", data={"username": name, "password": PASSWORD, "login_token": token})

    def csrf(self, path="/admin/", client=None):
        return re.search(r'name="csrf_token" value="([^"]+)"', (client or self.client).get(path).text).group(1)

    def post(self, path, data=None, client=None, **kw):
        client = client or self.client
        data = dict(data or {})
        data["csrf_token"] = self.csrf("/admin/account", client)
        return client.post(path, data=data, **kw)

    def conn(self):
        conn = db.connect(self.db_path)
        self.addCleanup(conn.close)
        return conn


class PermissionTests(V3Base):
    def test_role_table(self):
        self.assertEqual(set(PERMISSIONS), set(ROLES))
        self.assertTrue(can("super_admin", "users.manage"))
        self.assertFalse(can("editor", "users.manage"))
        self.assertFalse(can("analyst", "kb.edit"))
        self.assertFalse(can("nobody", "kb.edit"))
        self.assertFalse(can("editor", "no.such.permission"))

    def test_permission_matrix_is_enforced_on_the_server(self):
        for name, role in (("boss", "super_admin"), ("eddie", "editor"), ("ana", "analyst")):
            client = self.app.test_client()
            self.assertEqual(self.login(name, client).status_code, 302)
            for method, path, permission in ROUTES:
                if method == "GET":
                    response = client.get(path)
                else:
                    response = client.post(path, data={"csrf_token": self.csrf("/admin/account", client)})
                allowed = permission is None or can(role, permission)
                label = "%s %s %s" % (role, method, path)
                if allowed:
                    self.assertNotIn(response.status_code, (401, 403), label)
                else:
                    self.assertEqual(response.status_code, 403, label)

    def test_anonymous_gets_nothing(self):
        for method, path, _permission in ROUTES:
            response = self.client.get(path) if method == "GET" else self.client.post(path, data={})
            self.assertIn(response.status_code, (302, 401), path)

    def test_denied_attempts_are_audited(self):
        client = self.app.test_client()
        self.login("ana", client)
        self.assertEqual(client.get("/admin/users").status_code, 403)
        rows = self.conn().execute("SELECT admin_username, detail FROM audit_events WHERE action='denied'").fetchall()
        self.assertEqual([(r[0], r[1]) for r in rows], [("ana", "/admin/users")])

    def test_navigation_hides_pages_of_other_roles(self):
        client = self.app.test_client()
        self.login("ana", client)
        page = client.get("/admin/").text
        self.assertIn("/admin/analytics", page)
        self.assertNotIn("/admin/users", page)
        self.assertNotIn("/admin/intents", page)
        self.assertNotIn("/admin/backup", page)

    def test_role_change_signs_the_user_out_and_disabled_user_cannot_use_session(self):
        client = self.app.test_client()
        self.login("eddie", client)
        self.assertEqual(client.get("/admin/intents").status_code, 200)
        conn = self.conn()
        uid = conn.execute("SELECT id FROM admin_users WHERE username='eddie'").fetchone()[0]
        auth.set_role(conn, uid, "analyst")
        self.assertEqual(client.get("/admin/intents").status_code, 302)       # session was removed
        self.login("eddie", client)
        self.assertEqual(client.get("/admin/intents").status_code, 403)
        auth.set_disabled(conn, uid, True)
        self.assertEqual(client.get("/admin/").status_code, 302)

    def test_csrf_is_still_required_for_privileged_posts(self):
        self.login()
        for path in ("/admin/users", "/admin/backup/download", "/admin/announcements", "/admin/versions/1/rollback"):
            self.assertEqual(self.client.post(path, data={}).status_code, 403, path)

    def test_last_super_admin_is_protected(self):
        conn = self.conn()
        boss = conn.execute("SELECT id FROM admin_users WHERE username='boss'").fetchone()[0]
        with self.assertRaises(auth.AuthError):
            auth.set_role(conn, boss, "editor")
        with self.assertRaises(auth.AuthError):
            auth.set_disabled(conn, boss, True)
        auth.create_admin(conn, "boss2", PASSWORD, "super_admin")
        auth.set_role(conn, boss, "editor")                                   # allowed now

    def test_user_management_page(self):
        self.login()
        r = self.post("/admin/users", {"op": "create", "username": "newbie", "password": PASSWORD, "role": "analyst"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.conn().execute("SELECT role FROM admin_users WHERE username='newbie'").fetchone()[0], "analyst")
        bad = self.post("/admin/users", {"op": "create", "username": "x1", "password": "short", "role": "root"})
        self.assertEqual(bad.status_code, 422)
        dup = self.post("/admin/users", {"op": "create", "username": "NEWBIE", "password": PASSWORD, "role": "editor"})
        self.assertEqual(dup.status_code, 422)
        self.assertEqual(self.post("/admin/users", {"op": "nonsense"}).status_code, 400)


class HistoryTests(V3Base):
    def save_intent(self, tag, client=None):
        return self.post("/admin/intents/save", {
            "tag": tag, "title_en": tag, "title_tr": tag, "patterns": tag + "zz", "keywords": "", "ex_tr": tag + "zz var mı",
            "ex_en": "", "resp_tr": "cevap " + tag, "resp_en": "answer " + tag}, client)

    def test_publish_records_versions_and_rollback_restores(self):
        self.login()
        conn = self.conn()
        n0 = len(kbstore.list_versions(conn))
        self.assertGreaterEqual(n0, 1)                                         # the seed
        self.assertEqual(self.save_intent("historyone").status_code, 302)
        versions = kbstore.list_versions(conn)
        self.assertEqual(len(versions), n0 + 1)
        before_id = versions[1]["id"]
        diff = kbstore.diff_data(kbstore.get_version(conn, before_id)["data"], kbstore.export_data(conn))
        self.assertEqual(diff["added"], ["historyone"])
        self.assertEqual(self.client.get("/admin/versions?id=%d" % before_id).status_code, 200)
        self.assertIn("historyone", self.client.get("/admin/versions?id=%d" % before_id).text)
        r = self.post("/admin/versions/%d/rollback" % before_id, {"confirm": "yes"})
        self.assertEqual(r.status_code, 302)
        tags = [i["tag"] for i in kbstore.export_data(conn)["intents"]]
        self.assertNotIn("historyone", tags)
        self.assertEqual(len(kbstore.list_versions(conn)), n0 + 2)             # rollback is a new version
        self.assertEqual(self.post("/admin/versions/999999/rollback", {"confirm": "yes"}).status_code, 422)
        self.assertEqual(self.client.get("/admin/versions?id=999999").status_code, 404)

    def test_rollback_needs_confirmation(self):
        self.login()
        self.save_intent("keepme")
        vid = kbstore.list_versions(self.conn())[1]["id"]
        self.post("/admin/versions/%d/rollback" % vid, {})
        self.assertIn("keepme", [i["tag"] for i in kbstore.export_data(self.conn())["intents"]])

    def test_failed_publish_leaves_no_version(self):
        self.login()
        conn = self.conn()
        n = len(kbstore.list_versions(conn))
        self.post("/admin/intents/save", {"tag": "bad", "title_en": "x", "title_tr": "x", "patterns": "(", "ex_tr": "x", "resp_tr": "x"})
        self.assertEqual(len(kbstore.list_versions(conn)), n)

    def test_history_is_capped(self):
        conn = db.init_db(":memory:")
        self.addCleanup(conn.close)
        kbstore.seed_from_json(conn, ROOT / "data" / "intents.json")
        for i in range(kbstore.MAX_VERSIONS + 5):
            kbstore.record_version(conn, "t", "n%d" % i)
        self.assertEqual(len(kbstore.list_versions(conn)), kbstore.MAX_VERSIONS)

    def test_editor_can_use_history_but_analyst_cannot(self):
        ed, ana = self.app.test_client(), self.app.test_client()
        self.login("eddie", ed)
        self.login("ana", ana)
        self.assertEqual(ed.get("/admin/versions").status_code, 200)
        self.assertEqual(ana.get("/admin/versions").status_code, 403)


class BackupTests(V3Base):
    def test_download_is_a_valid_sqlite_file_and_restore_round_trip(self):
        self.login()
        r = self.post("/admin/backup/download")
        self.assertEqual(r.status_code, 200)
        data = r.data
        self.assertTrue(data.startswith(b"SQLite format 3"))
        self.assertIn("attachment", r.headers["Content-Disposition"])
        self.assertEqual(r.headers["Cache-Control"], "no-store")
        self.post("/admin/announcements", {"op": "create", "title_tr": "sonra", "title_en": "later", "published": "1"})
        conn = self.conn()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM announcements WHERE title_en='later'").fetchone()[0], 1)
        r = self.post("/admin/backup/restore", {"confirm": "yes", "file": (io.BytesIO(data), "b.db")}, content_type="multipart/form-data")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/admin/login"))
        conn = self.conn()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM announcements WHERE title_en='later'").fetchone()[0], 0)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM admin_sessions").fetchone()[0], 0)
        self.assertEqual(self.client.get("/admin/").status_code, 302)           # signed out
        self.assertTrue(list((self.db_path.parent / "backups").glob("before-restore-*.db")))   # safety copy
        self.assertEqual(self.client.get("/api/config").status_code, 200)
        self.assertEqual(db.schema_version(conn), db.SCHEMA_VERSION)

    def test_bad_files_are_refused_and_nothing_changes(self):
        self.login()
        for name, content in (("a.db", b"not a database"), ("b.db", b""), ("c.db", b"SQLite format 3\x00" + b"x" * 200)):
            r = self.post("/admin/backup/restore", {"confirm": "yes", "file": (io.BytesIO(content), name)},
                          content_type="multipart/form-data")
            self.assertEqual(r.status_code, 422, name)
        self.assertEqual(self.post("/admin/backup/restore", {"confirm": "yes"}, content_type="multipart/form-data").status_code, 422)
        self.assertEqual(self.client.get("/admin/").status_code, 200)            # still signed in

    def test_check_backup_rules(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.db"
            conn = db.init_db(path)
            conn.close()
            self.assertTrue(any("administrator" in p for p in backup.check_backup(str(path))))      # no admin yet
            conn = db.connect(path)
            auth.create_admin(conn, "someone", PASSWORD)
            conn.close()
            self.assertEqual(backup.check_backup(str(path)), [])
            conn = db.connect(path)
            conn.execute("PRAGMA user_version = 99")
            conn.close()
            self.assertTrue(any("schema" in p for p in backup.check_backup(str(path))))

    def test_old_schema_backup_is_migrated_on_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            old = Path(folder) / "v1.db"
            conn = sqlite3.connect(old)
            conn.row_factory = sqlite3.Row
            for statement in db._statements(db.MIGRATIONS[0]):
                conn.execute(statement)
            conn.execute("PRAGMA user_version = 1")
            conn.execute("INSERT INTO admin_users(username, password_hash, created_at) VALUES ('old', 'x', '2025-01-01T00:00:00Z')")
            conn.commit()
            conn.close()
            live = db.init_db(Path(folder) / "live.db")
            self.addCleanup(live.close)
            backup.restore(live, str(Path(folder) / "live.db"), str(old))
            self.assertEqual(db.schema_version(live), db.SCHEMA_VERSION)
            self.assertEqual(live.execute("SELECT role FROM admin_users WHERE username='old'").fetchone()[0], "super_admin")


class MigrationTests(unittest.TestCase):
    def test_v1_database_migrates_and_keeps_data(self):
        conn = sqlite3.connect(":memory:", isolation_level=None)
        conn.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        for statement in db._statements(db.MIGRATIONS[0]):
            conn.execute(statement)
        conn.execute("PRAGMA user_version = 1")
        conn.execute("INSERT INTO admin_users(username, password_hash, created_at) VALUES ('a', 'h', 't')")
        self.assertEqual(db.migrate(conn), db.SCHEMA_VERSION - 1)
        self.assertEqual(conn.execute("SELECT role FROM admin_users").fetchone()[0], "super_admin")
        for table in ("kb_versions", "announcements", "campus_events", "faq_items", "tickets"):
            conn.execute("SELECT COUNT(*) FROM " + table)
        self.assertEqual(db.migrate(conn), 0)
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("UPDATE admin_users SET role='root'")


class QualityTests(V3Base):
    def test_quality_page_runs_real_benchmark(self):
        self.login()
        page = self.client.get("/admin/quality")
        self.assertIn("No benchmark has been run", page.text)
        r = self.post("/admin/quality")
        self.assertEqual(r.status_code, 302)
        page = self.client.get("/admin/quality?done=1").text
        stored = quality.last_benchmark(self.conn())
        self.assertEqual(stored["dev"]["total"], stored["dev"]["correct"] + stored["dev"]["failure_count"])
        self.assertGreater(stored["dev"]["total"], 400)
        self.assertIn("%.1f%%" % (stored["dev"]["accuracy"] * 100), page)
        self.assertIn("Confidence distribution", page)
        self.assertIn("Failed examples", page)
        self.assertEqual(stored["by"], "boss")

    def test_analyst_may_run_but_not_edit(self):
        ana = self.app.test_client()
        self.login("ana", ana)
        self.assertEqual(self.post("/admin/quality", client=ana).status_code, 302)
        self.assertEqual(ana.get("/admin/intents").status_code, 403)

    def test_kb_health(self):
        from src.knowledge import load_knowledge
        health = quality.kb_health(load_knowledge(ROOT / "data" / "intents.json"))
        self.assertEqual(health["intents"], 60)
        self.assertGreater(health["synonym_groups"], 20)


class ModuleTests(V3Base):
    def test_announcement_crud_and_public_page(self):
        self.login()
        r = self.post("/admin/announcements", {"op": "create", "title_tr": "Merhaba dünya", "title_en": "Hello world",
                                               "body_en": "Body <b>x</b>", "published": "1"})
        self.assertEqual(r.status_code, 302)
        public = self.client.get("/announcements?lang=en").text
        self.assertIn("Hello world", public)
        self.assertIn("Body &lt;b&gt;x&lt;/b&gt;", public)                      # escaped
        self.assertIn("Merhaba dünya", self.client.get("/announcements").text)
        row = self.conn().execute("SELECT id FROM announcements WHERE title_en='Hello world'").fetchone()
        self.post("/admin/announcements", {"op": "save", "id": row[0], "title_tr": "a", "title_en": "Changed title", "published": "1"})
        self.assertIn("Changed title", self.client.get("/announcements?lang=en").text)
        self.assertEqual(self.client.get("/announcements?lang=en").text.count("Hello world"), 0)
        self.post("/admin/announcements", {"op": "save", "id": row[0], "title_tr": "a", "title_en": "Changed title"})   # no checkbox: unpublished
        self.assertNotIn("Changed title", self.client.get("/announcements?lang=en").text)
        self.post("/admin/announcements", {"op": "delete", "id": row[0]})
        self.assertEqual(self.conn().execute("SELECT COUNT(*) FROM announcements WHERE id=?", (row[0],)).fetchone()[0], 0)

    def test_validation(self):
        self.login()
        self.assertEqual(self.post("/admin/events", {"op": "create", "title_tr": "a", "title_en": "b", "starts_on": "2025-13-40"}).status_code, 422)
        self.assertEqual(self.post("/admin/events", {"op": "create", "title_tr": "a", "title_en": "b", "starts_on": "2025-05-02",
                                                     "ends_on": "2025-05-01"}).status_code, 422)
        self.assertEqual(self.post("/admin/events", {"op": "create", "title_tr": "", "title_en": "b", "starts_on": "2025-05-02"}).status_code, 422)
        self.assertEqual(self.post("/admin/faq", {"op": "create", "question_tr": "q" * 300}).status_code, 422)
        self.assertEqual(self.client.get("/admin/events?edit=99999").status_code, 404)
        self.assertEqual(self.post("/admin/faq", {"op": "delete", "id": "99999"}).status_code, 422)

    def test_calendar_and_events_are_separate_kinds(self):
        self.login()
        self.post("/admin/calendar", {"op": "create", "title_tr": "Takvim", "title_en": "Cal item", "starts_on": "2099-01-05", "published": "1"})
        self.post("/admin/events", {"op": "create", "title_tr": "Etkin", "title_en": "Event item", "starts_on": "2099-01-06", "published": "1"})
        self.assertIn("Cal item", self.client.get("/calendar?lang=en").text)
        self.assertNotIn("Event item", self.client.get("/calendar?lang=en").text)
        self.assertIn("Event item", self.client.get("/events?lang=en").text)
        cal_id = self.conn().execute("SELECT id FROM campus_events WHERE kind='academic' AND title_en='Cal item'").fetchone()[0]
        self.assertEqual(self.client.get("/admin/events?edit=%d" % cal_id).status_code, 404)     # wrong kind

    def test_faq_search(self):
        self.login()
        self.post("/admin/faq", {"op": "create", "question_tr": "Otopark ücreti nedir", "question_en": "Parking fee zebra",
                                 "answer_tr": "x", "answer_en": "y", "published": "1"})
        self.assertIn("zebra", self.client.get("/faq?lang=en&q=zebra").text)
        self.assertNotIn("zebra", self.client.get("/faq?lang=en&q=nomatchatall").text)
        self.assertNotIn("zebra", self.client.get("/faq?lang=en&q=%27%3B+DROP+TABLE+faq_items%3B--").text)
        self.assertEqual(self.conn().execute("SELECT COUNT(*) FROM faq_items").fetchone()[0], 3)   # 2 demo + 1

    def test_demo_content_is_labelled(self):
        for page in ("announcements", "calendar", "events", "faq"):
            text = self.client.get("/%s?lang=en" % page).text
            self.assertIn("sample (demo) data", text)
        rows = campus.list_rows(self.conn(), "announcements")
        self.assertTrue(all("Demo" in r["title_en"] for r in rows))

    def test_chatbot_excludes_unreviewed_live_data(self):
        self.login()
        self.post("/admin/announcements", {"op": "create", "title_tr": "Yeni kural", "title_en": "Brand new rule", "published": "1"})
        reply = self.client.post("/api/chat", json={"message": "where are the announcements", "language": "en"}).get_json()["reply"]
        self.assertEqual(reply["intent"], "announcements")
        self.assertNotIn("Brand new rule", reply["text"])
        fresh = self.app.test_client()
        reply = fresh.post("/api/chat", json={"message": "akademik takvim", "language": "tr"}).get_json()["reply"]
        self.assertEqual(reply["intent"], "academic_calendar")
        self.assertNotIn("Yaklaşan kayıtlar", reply["text"])
        self.assertEqual("missing",reply["reason"])
        reply = self.client.post("/api/chat", json={"message": "what are the library hours", "language": "en"}).get_json()["reply"]
        self.assertNotIn("Coming up", reply["text"])


class TicketTests(V3Base):
    def submit(self, **extra):
        data = {"category": "it", "subject": "Projector broken", "message": "The projector in room B12 does not work.",
                "contact": "", "lang": "en"}
        data.update(extra)
        return self.client.post("/support", data=data)

    def test_submit_track_and_admin_reply(self):
        r = self.submit()
        self.assertEqual(r.status_code, 200)
        code = re.search(r"T-[0-9A-F]{10}", r.text).group(0)
        found = self.client.get("/support?lang=en&code=" + code).text
        self.assertIn("Open", found)
        self.assertIn("Projector broken", found)
        self.login("eddie")
        tid = self.conn().execute("SELECT id FROM tickets WHERE code=?", (code,)).fetchone()[0]
        self.assertEqual(self.post("/admin/tickets/%d" % tid, {"status": "resolved", "reply": "Fixed today"}).status_code, 302)
        self.assertIn("Fixed today", self.client.get("/support?lang=en&code=" + code).text)
        self.assertIn(code, self.client.get("/admin/tickets").text)
        self.assertEqual(self.post("/admin/tickets/%d" % tid, {"status": "bogus", "reply": ""}).status_code, 422)

    def test_validation_and_unknown_code(self):
        self.assertEqual(self.submit(subject="x").status_code, 422)
        self.assertEqual(self.submit(message="short").status_code, 422)
        self.assertEqual(self.submit(contact="c" * 200).status_code, 422)
        self.assertIn("No request was found", self.client.get("/support?lang=en&code=T-0000000000").text)
        self.assertIn("No request was found", self.client.get("/support?lang=en&code=%27+OR+1%3D1--").text)
        self.assertEqual(self.conn().execute("SELECT COUNT(*) FROM tickets").fetchone()[0], 0)

    def test_html_in_ticket_is_escaped_everywhere(self):
        r = self.submit(subject="<script>alert(1)</script>", message="<img src=x onerror=alert(1)> and more text")
        code = re.search(r"T-[0-9A-F]{10}", r.text).group(0)
        self.assertNotIn("<script>alert(1)</script>", self.client.get("/support?lang=en&code=" + code).text)
        self.login("eddie")
        page = self.client.get("/admin/tickets").text
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertNotIn("<img src=x", page)

    def test_submission_is_rate_limited_and_cross_origin_refused(self):
        codes = [self.submit().status_code for _ in range(7)]
        self.assertIn(429, codes)
        self.assertEqual(self.client.post("/support", data={}, headers={"Origin": "http://evil.example"}).status_code, 403)

    def test_codes_are_unique_and_random(self):
        conn = db.init_db(":memory:")
        self.addCleanup(conn.close)
        codes = {campus.create_ticket(conn, "it", "subject", "a long enough message", "", "en") for _ in range(50)}
        self.assertEqual(len(codes), 50)

    def test_purge_closed_tickets(self):
        conn = db.init_db(":memory:")
        self.addCleanup(conn.close)
        code = campus.create_ticket(conn, "it", "subject", "a long enough message", "", "en")
        conn.execute("UPDATE tickets SET status='closed', updated_at='2000-01-01T00:00:00Z'")
        self.assertEqual(campus.purge_closed_tickets(conn), 1)
        self.assertIsNone(campus.ticket_by_code(conn, code))


class LanguageTests(V3Base):
    def test_every_translated_string_has_turkish(self):
        missing = []
        for path in (ROOT / "web" / "templates" / "admin").glob("*.html"):
            for match in re.finditer(r"_\('((?:[^'\\]|\\.)*)'\)", path.read_text(encoding="utf-8")):
                text = match.group(1).replace("\\'", "'")
                if text not in admin_i18n.TR:
                    missing.append((path.name, text))
        self.assertEqual(missing, [])

    def test_switching_language(self):
        self.login()
        self.assertIn("Dashboard", self.client.get("/admin/").text)
        r = self.client.get("/admin/lang/tr?next=/admin/users")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/admin/users"))
        page = self.client.get("/admin/users").text
        self.assertIn("Kullanıcılar ve roller", page)
        self.assertIn('lang="tr"', page)
        self.assertEqual(self.client.get("/admin/lang/xx").status_code, 404)
        evil = self.client.get("/admin/lang/en?next=//evil.example")
        self.assertTrue(evil.headers["Location"].endswith("/admin/"))


if __name__ == "__main__":
    unittest.main()
