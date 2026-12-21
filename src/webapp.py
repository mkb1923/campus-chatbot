"""Flask web interface for KampüsBot (public chat API + page) and the admin panel.

Privacy design
    * The server does **not** store conversations. The chat history lives in the
      browser (``localStorage``); every conversation therefore stays on the
      device that made it, and the server has no conversation data that could
      leak to someone else.
    * Between messages the bot needs a little context (language, last topic,
      pending question). It is sent back to the browser as a *signed* state
      token and returned with the next message, so nothing is kept per user
      on the server. (The older single-slot signed cookie is still set.)
    * Usage statistics are anonymous (see ``analytics.py``): no text, no IP.
    * A text log of redacted messages is written only if ``log_path`` is given.

Endpoints
    GET  /                 the chat page
    GET  /api/config       bot name, limits, categories, topics, suggestions
    POST /api/chat         {"message", "language", "state"} -> reply (+ new state token)
    POST /api/feedback     {"token", "rating": 1|-1}
    POST /api/reset        forget the cookie state of this browser
    GET  /healthz          liveness check
    /admin/...             administration (see ``admin.py``)
"""

from __future__ import annotations

import atexit
import contextlib
import logging
import os
import secrets
import shutil
import sqlite3
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlsplit

from flask import Flask, Response, g, jsonify, render_template, request, session
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.exceptions import HTTPException

from src import analytics, campus, evidence, kbstore, policy
from src.bot import META_TAGS, Chatbot
from src.conversation_log import ConversationLogger
from src.db import connect, init_db
from src.knowledge import KnowledgeBase
from src.language import detect_language
from src.webutil import MAX_MESSAGE_CHARS, RATE_LIMIT, RateLimiter, api_error, clean_message

__all__ = ["create_app", "RateLimiter", "clean_message", "MAX_MESSAGE_CHARS"]

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA = BASE_DIR / "data" / "intents.json"
DEFAULT_DB = BASE_DIR / "instance" / "campusbot.db"
MAX_BODY_BYTES = 8192  # JSON API requests
MAX_UPLOAD_BYTES = 1_048_576  # admin knowledge-base import
MAX_RESTORE_BYTES = 64 * 1_048_576  # database restore (only /admin/backup/restore may be this large)
STATE_MAX_AGE = 7 * 24 * 3600
_log = logging.getLogger("campus-chatbot")

ERRORS = {
    "invalid_json": ('Send a JSON body such as {"message": "..."}.', 400),
    "invalid_message": ("'message' must be text.", 400),
    "empty_message": ("The message is empty.", 400),
    "message_too_long": ("The message is too long (maximum %d characters)." % MAX_MESSAGE_CHARS, 400),
}


LIVE_TAGS = frozenset({"announcements", "events_calendar", "academic_calendar", "faq_directory"})


class AppContext:
    """Objects shared by all requests of one app (also used by the admin blueprint)."""

    def __init__(
        self, db_path: Path, seed_path: Path, log_path: Any, secret: str, rate_limit: int, store_unanswered: bool, secure_cookies: bool
    ) -> None:
        self.db_path, self.seed_path, self.log_path = db_path, seed_path, log_path
        self.store_unanswered, self.secure_cookies = store_unanswered, secure_cookies
        self.state_signer = URLSafeTimedSerializer(secret, salt="chat-state")
        self.feedback_signer = URLSafeTimedSerializer(secret, salt="chat-feedback")
        self.chat_limiter = RateLimiter(limit=rate_limit)
        self.ticket_limiter = RateLimiter(limit=5, window=3600.0)
        self.lookup_limiter = RateLimiter(limit=30, window=600.0)  # V4: ticket-code look-ups (slows down guessing)
        self.feedback_limiter = RateLimiter(limit=max(rate_limit * 2, 10))
        self.login_limiter = RateLimiter(limit=8, window=300.0)
        self._kb: Optional[KnowledgeBase] = None
        self._kb_version = -1
        self._lock = threading.Lock()

    def invalidate(self) -> None:
        with self._lock:
            self._kb = None

    def knowledge(self, conn: sqlite3.Connection) -> KnowledgeBase:
        """The live knowledge base; rebuilt automatically when an administrator publishes a change."""
        version = kbstore.kb_version(conn)
        with self._lock:
            if self._kb is None or version != self._kb_version:
                self._kb = kbstore.load_knowledge_db(conn)
                self._kb_version = version
            return self._kb


def create_app(
    data_path: Any = None,
    log_path: Any = None,
    secret_key: Optional[str] = None,
    rate_limit: int = RATE_LIMIT,
    db_path: Any = None,
    uskudar_mode=False,
) -> Flask:
    """Build the Flask app.

    data_path - JSON knowledge file used to fill an empty database on first start
    log_path  - file for the redacted text log; None turns the text log off
    db_path   - SQLite file; None creates a temporary database that is deleted at exit
    """
    if db_path is None:
        folder = tempfile.mkdtemp(prefix="campusbot-")
        atexit.register(shutil.rmtree, folder, True)
        db_path = Path(folder) / "campusbot.db"
    secret = secret_key or os.environ.get("CAMPUS_BOT_SECRET") or secrets.token_hex(32)
    ctx = AppContext(
        Path(db_path),
        Path(data_path or DEFAULT_DATA),
        log_path,
        secret,
        rate_limit,
        os.environ.get("CAMPUS_BOT_STORE_UNANSWERED") == "1",
        os.environ.get("CAMPUS_BOT_SECURE_COOKIES") == "1",
    )
    boot = init_db(ctx.db_path)
    try:
        kbstore.seed_from_json(boot, ctx.seed_path)
    except FileNotFoundError:
        raise ValueError("knowledge file not found: " + str(ctx.seed_path))
    except kbstore.KnowledgeError as error:
        raise ValueError("knowledge file is not valid: " + str(error))
    evidence.migrate(boot)
    from src import uskudar

    if uskudar_mode:
        uskudar.install(boot)
        uskudar.INDEX.prepare()
    else:
        campus.seed_demo(boot)
    ctx.knowledge(boot)
    boot.close()

    app = Flask(
        __name__,
        template_folder=str(BASE_DIR / "web" / "templates"),
        static_folder=str(BASE_DIR / "web" / "static"),
        static_url_path="/static",
    )
    app.config.update(
        USKUDAR=uskudar_mode,
        SECRET_KEY=secret,
        MAX_CONTENT_LENGTH=MAX_RESTORE_BYTES,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=ctx.secure_cookies,
        JSON_SORT_KEYS=False,
    )
    app.extensions["campus"] = ctx

    def db() -> sqlite3.Connection:
        if "db" not in g:
            g.db = connect(ctx.db_path)
        return g.db

    app.config["GET_DB"] = db

    @app.teardown_appcontext
    def close_db(_exc: Optional[BaseException]) -> None:
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()

    if os.environ.get("CAMPUS_BOT_TRUST_PROXY") == "1":  # behind one reverse proxy: use the real client address
        from werkzeug.middleware.proxy_fix import ProxyFix

        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)  # type: ignore[method-assign]

    from src.admin import admin_bp  # imported here: admin.py reads app.extensions["campus"]
    from src.public_pages import pub_bp

    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(pub_bp)
    from src.documents import documents

    app.register_blueprint(documents)

    # ----- request hooks -------------------------------------------------

    @app.before_request
    def same_origin_for_posts():
        if uskudar_mode and request.blueprint == pub_bp.name:
            return api_error("unavailable", "Legacy demo page disabled.", 404)
        if request.path.startswith("/api/") and (request.content_length or 0) > MAX_BODY_BYTES:
            return api_error("payload_too_large", "The request is too large.", 413)
        if request.path != "/admin/backup/restore" and (request.content_length or 0) > MAX_UPLOAD_BYTES:
            return api_error("payload_too_large", "The request is too large.", 413)
        if request.method == "POST":
            origin = request.headers.get("Origin")
            if origin and urlsplit(origin).netloc != request.host:
                return api_error("forbidden", "Cross-origin requests are not allowed.", 403)
        return None

    @app.after_request
    def security_headers(response: Response) -> Response:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        # microphone: only this site (voice input); camera and location stay off
        response.headers["Permissions-Policy"] = "camera=(), microphone=(self), geolocation=()"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        if ctx.secure_cookies:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.path == "/" or request.path.startswith(("/api/", "/admin", "/support")):
            response.headers["Cache-Control"] = "no-store"
        return response

    # ----- helpers -------------------------------------------------------

    def catalogue(kb: KnowledgeBase) -> Dict[str, Any]:
        def topic_of(i):
            return {
                "tag": i.tag,
                "title": i.title,
                "category": i.category,  # noqa: E731
                "example": {lg: (i.examples.get(lg) or [""])[0] for lg in ("tr", "en")},
            }

        services = [i for i in kb.intents if i.tag not in META_TAGS]
        categories = [
            {"slug": c.slug, "title": c.title, "icon": c.icon, "topics": [topic_of(i) for i in services if i.category == c.slug]}
            for c in kb.categories
        ]
        return {
            "categories": [c for c in categories if c["topics"]],
            "other": [topic_of(i) for i in services if i.category not in {c.slug for c in kb.categories}],
            "topics": [topic_of(i) for i in services],
        }

    # ----- pages and API -------------------------------------------------

    @app.get("/")
    def index():
        kb = ctx.knowledge(db())
        return render_template(
            "index.html", bot_name=kb.bot_name, max_chars=MAX_MESSAGE_CHARS, demo_data=kb.demo_data, text_log=bool(log_path)
        )

    @app.get("/locales")
    def locales():
        return jsonify(policy.LANG)

    @app.get("/api/diagnostics")
    def diagnostics():
        if not uskudar_mode:
            return jsonify(application="classic", model_ready=False)
        from src.embeddings import MODEL

        index = uskudar.INDEX
        seed = db().execute("SELECT 1 FROM uu_meta WHERE key='seed8'").fetchone()
        live = db().execute("SELECT count(DISTINCT topic) FROM evidence WHERE status='live' AND expires>date('now')").fetchone()[0]
        return jsonify(
            application="Campus V8",
            knowledge="uskudar-8" if seed else "not-seeded",
            engine=index.status,
            model=MODEL,
            model_ready=index.encoder is not None,
            model_issue=index.problem,
            active_topics=live,
            indexed_topics=len(index.docs),
            ready=bool(seed and live),
        )

    @app.get("/readyz")
    def ready():
        db().execute("SELECT id FROM evidence LIMIT 1")
        return jsonify(status="ok")

    @app.get("/healthz")
    def health():
        try:
            app.config["GET_DB"]().execute("SELECT 1").fetchone()
        except Exception:  # database unreachable: tell the load balancer
            _log.error("health check: database error")
            return jsonify({"status": "database_error"}), 503
        return jsonify({"status": "ok"})

    @app.get("/api/config")
    def config():
        if uskudar_mode:
            return jsonify(
                bot_name="Campus · Üsküdar",
                demo_data=False,
                engine="reviewed-uskudar",
                default_language="tr",
                max_chars=MAX_MESSAGE_CHARS,
                topics=[{"tag": r["topic"], "title": r["title"]} for r in uskudar.ROWS],
            )
        kb = ctx.knowledge(db())
        sample = Chatbot(kb)
        data = catalogue(kb)
        return jsonify(
            {
                "bot_name": kb.bot_name,
                "max_chars": MAX_MESSAGE_CHARS,
                "demo_data": kb.demo_data,
                "engine": "reviewed-extracts",
                "text_log": bool(log_path),
                "default_language": kb.settings["default_language"],
                "suggestions": {lang: sample.suggestions(lang, count=6) for lang in ("tr", "en")},
                **data,
            }
        )

    @app.post("/api/chat")
    def chat():
        wait = ctx.chat_limiter.check(request.remote_addr or "unknown")
        if wait:
            response, status = api_error("rate_limited", "Too many messages. Please wait a moment.", 429)
            response.headers["Retry-After"] = str(int(wait))
            return response, status
        if not request.is_json:
            return api_error("invalid_json", *ERRORS["invalid_json"])
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return api_error("invalid_json", *ERRORS["invalid_json"])
        message, problem = clean_message(data.get("message"))
        if problem:
            return api_error(problem, *ERRORS[problem])

        conn = db()
        started = time.perf_counter()
        sid = session.setdefault("sid", secrets.token_hex(16))
        state = session.get("state", {})
        if "state" in data:
            state = {}
            if isinstance(data["state"], str) and data["state"]:
                with contextlib.suppress(BadSignature):
                    state = ctx.state_signer.loads(data["state"], max_age=STATE_MAX_AGE)
        if not isinstance(state, dict) or state.get("sid") != sid:
            state = {}
        lang = data.get("language")
        if not isinstance(lang, str) or lang not in policy.LANG:
            lang = detect_language(message, state.get("lang", "tr"))
        if uskudar_mode and lang in ("tr", "en") and data.get("auto_lang") is True and len(message.split()) >= 3:
            lang = detect_language(message, lang)
        previous = state.get("topic") if state.get("lang") == lang else None
        memory = dict(state.get("memory", {})) if previous else {}
        reply = uskudar.answer(conn, message, lang, previous, memory) if uskudar_mode else policy.answer(conn, message, lang, previous)
        state = {"sid": sid, "lang": lang, "topic": reply["intent"], "memory": memory}
        if data.get("private"):
            session.pop("state", None)
        else:
            session["state"] = state
        elapsed = (time.perf_counter() - started) * 1000
        if log_path and not data.get("private"):
            ConversationLogger(log_path, sid[:8]).log(message, reply["text"], reply["intent"], reply["confidence_score"], lang)
        event_id = None
        try:
            event_id = analytics.record_event(
                conn,
                lang=lang,
                kind=reply["kind"],
                intent_tag=reply["intent"],
                category=reply["category"],
                context_category=previous,
                confidence=reply["confidence"],
                confidence_score=reply["confidence_score"],
                response_ms=elapsed,
                corrected=reply["corrected"],
                text_if_unanswered=message if ctx.store_unanswered and not data.get("private") else None,
            )
        except sqlite3.Error as error:
            _log.error("analytics event not stored: %s", type(error).__name__)
        return jsonify(
            {
                "reply": reply,
                "state": ctx.state_signer.dumps(state),
                "feedback_token": ctx.feedback_signer.dumps(event_id) if event_id else None,
                "time": datetime.now().isoformat(timespec="seconds"),
            }
        )

    @app.post("/api/feedback")
    def feedback():
        if ctx.feedback_limiter.check(request.remote_addr or "unknown"):
            return api_error("rate_limited", "Too many requests.", 429)
        data = request.get_json(silent=True) if request.is_json else None
        if (
            not isinstance(data, dict)
            or not isinstance(data.get("token"), str)
            or data.get("rating") not in (1, -1)
            or isinstance(data.get("rating"), bool)
        ):
            return api_error("invalid_feedback", 'Send {"token": "...", "rating": 1 or -1}.', 400)
        try:
            event_id = ctx.feedback_signer.loads(data["token"], max_age=STATE_MAX_AGE)
        except BadSignature:
            return api_error("invalid_feedback", "The feedback token is not valid.", 400)
        if not isinstance(event_id, int) or not analytics.set_feedback(db(), event_id, data["rating"]):
            return api_error("invalid_feedback", "The feedback token is not valid.", 400)
        return jsonify({"status": "ok"})

    @app.post("/api/reset")
    def reset():
        session.pop("state", None)
        session.pop("sid", None)
        return jsonify({"status": "ok"})

    # ----- errors (generic text only: no paths, no stack traces) ----------

    @app.errorhandler(413)
    def too_large(_error_info):
        return api_error("payload_too_large", "The request is too large.", 413)

    @app.errorhandler(404)
    def not_found(_error_info):
        return api_error("not_found", "Not found.", 404)

    @app.errorhandler(405)
    def not_allowed(_error_info):
        return api_error("method_not_allowed", "Method not allowed.", 405)

    @app.errorhandler(Exception)
    def unexpected(error: Exception):
        if isinstance(error, HTTPException):
            return api_error("http_error", "The request could not be processed.", error.code or 400)
        _log.error("unhandled error: %s", type(error).__name__)
        return api_error("internal_error", "Something went wrong. Please try again.", 500)

    return app
