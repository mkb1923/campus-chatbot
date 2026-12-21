"""Administration panel (server-rendered pages, protected by login).

Security rules implemented here
    * Every route except the login page is wrapped by ``admin_required``: it checks the
      session cookie (random token, only its hash is stored, idle and absolute expiry).
    * Every POST must carry the session's CSRF token (form field or header).
    * Login: separate CSRF cookie, per-address rate limit, per-account lockout, generic errors.
    * Cookies are HttpOnly, SameSite=Strict, limited to /admin, Secure when configured.
    * All SQL is parameterised (see kbstore / auth / analytics); Jinja escapes all output;
      the pages use no inline scripts and no external resources (strict CSP).
    * Knowledge-base changes are validated inside a transaction and rolled back if invalid.
    * Every change is written to the audit trail (no passwords, no chat text).
"""

from __future__ import annotations

import json
import re
import secrets
import sqlite3
from functools import wraps
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from flask import Blueprint, Response, abort, current_app, g, make_response, redirect, render_template, request, url_for

from src import analytics, auth, kbstore
from src.admin_i18n import translate
from src.bot import Chatbot
from src.db import schema_version
from src.roles import can

admin_bp = Blueprint("admin", __name__)
COOKIE = "cb_admin"
LOGIN_COOKIE = "cb_login"
PAGE_SIZE = 40
ICONS = ["book", "utensils", "bus", "graduation", "wifi", "heart", "users", "info", "calendar", "map", "shield", "printer"]


def _ctx():
    return current_app.extensions["campus"]


def _db() -> sqlite3.Connection:
    return current_app.config["GET_DB"]()


def _cookie_args(max_age: Optional[int] = None) -> Dict[str, Any]:
    return {"httponly": True, "samesite": "Strict", "path": "/admin", "secure": _ctx().secure_cookies,
            "max_age": max_age}


def _safe_next(value: Optional[str]) -> str:
    if value and value.startswith("/admin") and "//" not in value and "\\" not in value and "\n" not in value:
        return value
    return url_for("admin.dashboard")


def admin_required(view_or_permission):
    """Protect a route: ``@admin_required`` (any signed-in administrator) or ``@admin_required("kb.edit")``.

    The role is read from the database on every request (never from the cookie), the permission is
    checked on the server (HTTP 403 when the role lacks it), and every POST needs the CSRF token.
    """
    permission = view_or_permission if isinstance(view_or_permission, str) else None

    def decorate(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            sess = auth.get_session(_db(), request.cookies.get(COOKIE))
            if sess is None:
                if request.method != "GET" or request.path.endswith((".csv", ".json")):
                    abort(401)
                return redirect(url_for("admin.login", next=request.path))
            g.admin = sess
            if request.method == "POST":
                given = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
                if not auth.csrf_ok(sess["csrf"], given):
                    abort(403)
            if permission and not can(sess["role"], permission):
                _record("denied", "permission", permission, request.path[:100])
                abort(403, description="permission")
            return view(*args, **kwargs)
        return wrapper
    return decorate if permission else decorate(view_or_permission)


@admin_bp.app_context_processor
def inject_admin() -> Dict[str, Any]:
    admin = g.get("admin")
    lang = _language()
    return {"admin": admin, "csrf_token": admin["csrf"] if admin else "", "alang": lang,
            "_": lambda text: translate(text, lang),
            "can": (lambda permission: bool(admin) and can(admin["role"], permission))}


@admin_bp.errorhandler(401)
def unauthorized(_error):
    return render_template("admin/error.html", title="Sign in required",
                           message="Your session is missing or has expired. Please sign in again."), 401


@admin_bp.errorhandler(403)
def forbidden(error):
    if getattr(error, "description", "") == "permission":
        return render_template("admin/error.html", title="No permission",
                               message="Your role is not allowed to open this page or do this action."), 403
    return render_template("admin/error.html", title="Request refused",
                           message="The security token of the form is missing or wrong. Reload the page and try again."), 403


LANG_COOKIE = "cb_alang"


def _language() -> str:
    value = request.cookies.get(LANG_COOKIE, "")
    return value if value in ("tr", "en") else "en"


@admin_bp.get("/lang/<code>")
def set_language(code: str):
    """Remember the interface language of the panel (a harmless cookie, so a plain link is enough)."""
    if code not in ("tr", "en"):
        abort(404)
    response = redirect(_safe_next(request.args.get("next")))
    response.set_cookie(LANG_COOKIE, code, path="/admin", samesite="Strict", max_age=365 * 24 * 3600,
                        secure=_ctx().secure_cookies)
    return response


def _record(action: str, entity: str = "", entity_id: Any = "", detail: str = "") -> None:
    auth.audit(_db(), g.admin["admin_id"], g.admin["username"], action, entity, entity_id, detail)


# ---------------------------------------------------------------- login / logout

@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    conn, ctx = _db(), _ctx()
    if auth.get_session(conn, request.cookies.get(COOKIE)):
        return redirect(url_for("admin.dashboard"))
    have_admin = conn.execute("SELECT 1 FROM admin_users LIMIT 1").fetchone() is not None
    error, status = None, 200
    if request.method == "POST":
        sent, expected = request.form.get("login_token", ""), request.cookies.get(LOGIN_COOKIE, "")
        wait = ctx.login_limiter.check(request.remote_addr or "unknown")
        if not (sent and expected) or not auth.csrf_ok(expected, sent):
            error, status = "The form expired. Please try again.", 400
        elif wait:
            error, status = "Too many sign-in attempts. Please wait a few minutes.", 429
        else:
            row = auth.authenticate(conn, request.form.get("username", ""), request.form.get("password", ""))
            if row is None:
                auth.audit(conn, None, "-", "login_failed")
                error, status = "Wrong user name or password, or the account is temporarily locked.", 401
            else:
                token, _csrf = auth.create_session(conn, row["id"])
                auth.audit(conn, row["id"], row["username"], "login")
                response = redirect(_safe_next(request.form.get("next")))
                response.set_cookie(COOKIE, token, **_cookie_args())
                response.delete_cookie(LOGIN_COOKIE, path="/admin")
                return response
    token = secrets.token_urlsafe(16)
    response = make_response(render_template("admin/login.html", error=error, have_admin=have_admin, login_token=token,
                                             next=_safe_next(request.values.get("next"))), status)
    response.set_cookie(LOGIN_COOKIE, token, **_cookie_args(max_age=900))
    return response


@admin_bp.post("/logout")
@admin_required
def logout():
    _record("logout")
    auth.delete_session(_db(), request.cookies.get(COOKIE))
    response = redirect(url_for("admin.login"))
    response.delete_cookie(COOKIE, path="/admin")
    return response


# ---------------------------------------------------------------- dashboard

@admin_bp.get("/")
@admin_required
def dashboard():
    conn = _db()
    count = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731  (fixed SQL, no user input)
    errors, warnings, _kb = kbstore.check_db(conn)
    start, end = analytics.parse_range(None, None)
    week = analytics.summary(conn, analytics.parse_range("%s" % _days_ago(6), None)[0], end)
    coverage=conn.execute("""SELECT COUNT(*) total, SUM(status='draft') draft,
        SUM(status='live' AND expires>date('now')) current, SUM(status='live' AND expires<=date('now')) expired
        FROM evidence""").fetchone()
    from src.uskudar import INDEX
    stale = conn.execute("SELECT title,lang,expires FROM evidence WHERE status='live'"
                         " AND expires<=date('now','+30 days') ORDER BY expires LIMIT 8").fetchall()
    return render_template("admin/dashboard.html",coverage=coverage, stale=stale, retrieval=INDEX.status, stats={
        "intents": count("SELECT COUNT(*) FROM intents"), "enabled": count("SELECT COUNT(*) FROM intents WHERE enabled = 1"),
        "categories": count("SELECT COUNT(*) FROM categories"), "followups": count("SELECT COUNT(*) FROM followups"),
        "examples": count("SELECT COUNT(*) FROM intent_examples"), "version": kbstore.kb_version(conn),
        "schema": schema_version(conn), "admins": count("SELECT COUNT(*) FROM admin_users"),
    }, errors=errors, warnings=warnings, week=week,
        recent=conn.execute("SELECT * FROM audit_events ORDER BY id DESC LIMIT 6").fetchall())


def _days_ago(days: int) -> str:
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc).date() - timedelta(days=days)).isoformat()


# ---------------------------------------------------------------- categories

@admin_bp.route("/categories", methods=["GET", "POST"])
@admin_required("kb.edit")
def categories():
    conn, problems, ok = _db(), [], request.args.get("done")
    if request.method == "POST":
        op = request.form.get("op", "")
        try:
            cid = int(request.form["id"]) if request.form.get("id", "").isdigit() else None
            if op == "delete":
                if request.form.get("confirm") != "yes":
                    raise kbstore.KnowledgeError(["tick the confirmation box to delete a category"])
                kbstore.publish(conn, lambda c: kbstore.delete_category(c, cid or 0), g.admin["username"], "delete category")
                _record("category_delete", "category", cid or "")
            elif op in ("create", "save"):
                form = request.form
                kbstore.publish(conn, lambda c: kbstore.save_category(
                    c, cid if op == "save" else None, form.get("slug", ""), form.get("title_tr", ""),
                    form.get("title_en", ""), form.get("icon", "info")), g.admin["username"], "category " + op)
                _record("category_" + op, "category", cid or form.get("slug", ""))
            else:
                abort(400)
            return redirect(url_for("admin.categories", done="1"))
        except kbstore.KnowledgeError as error:
            problems = error.problems
    rows = conn.execute(
        "SELECT c.*, (SELECT COUNT(*) FROM intents i WHERE i.category_id = c.id) AS n FROM categories c "
        "ORDER BY position, id").fetchall()
    return render_template("admin/categories.html", rows=rows, problems=problems, done=ok, icons=ICONS), (422 if problems else 200)


# ---------------------------------------------------------------- intents

def _like(text: str) -> str:
    return "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


@admin_bp.get("/intents")
@admin_required("kb.edit")
def intents():
    conn = _db()
    q = request.args.get("q", "").strip()[:80]
    category = request.args.get("category", "")
    status = request.args.get("status", "")
    page = max(1, int(request.args["page"])) if request.args.get("page", "").isdigit() else 1
    where, params = ["1 = 1"], []
    if q:
        like = _like(q)
        where.append("(i.tag LIKE ? ESCAPE '\\' OR i.title_tr LIKE ? ESCAPE '\\' OR i.title_en LIKE ? ESCAPE '\\' "
                     "OR EXISTS (SELECT 1 FROM intent_keywords k WHERE k.intent_id = i.id AND k.keyword LIKE ? ESCAPE '\\') "
                     "OR EXISTS (SELECT 1 FROM intent_examples e WHERE e.intent_id = i.id AND e.text LIKE ? ESCAPE '\\') "
                     "OR EXISTS (SELECT 1 FROM intent_responses r WHERE r.intent_id = i.id AND r.text LIKE ? ESCAPE '\\'))")
        params += [like] * 6
    if category == "none":
        where.append("i.category_id IS NULL")
    elif category:
        where.append("c.slug = ?")
        params.append(category)
    if status in ("enabled", "disabled"):
        where.append("i.enabled = ?")
        params.append(1 if status == "enabled" else 0)
    base = "FROM intents i LEFT JOIN categories c ON c.id = i.category_id WHERE " + " AND ".join(where)   # fixed fragments
    total = conn.execute("SELECT COUNT(*) " + base, params).fetchone()[0]
    rows = conn.execute(
        "SELECT i.id, i.tag, i.title_tr, i.title_en, i.enabled, i.updated_at, c.title_en AS category, "
        "(SELECT COUNT(*) FROM intent_examples e WHERE e.intent_id = i.id) AS examples, "
        "(SELECT COUNT(*) FROM followups f WHERE f.intent_id = i.id) AS followups " + base +
        " ORDER BY i.position, i.id LIMIT ? OFFSET ?", params + [PAGE_SIZE, (page - 1) * PAGE_SIZE]).fetchall()
    cats = conn.execute("SELECT slug, title_en FROM categories ORDER BY position, id").fetchall()
    return render_template("admin/intents.html", rows=rows, cats=cats, q=q, category=category, status=status, page=page,
                           pages=max(1, -(-total // PAGE_SIZE)), total=total, done=request.args.get("done"))


def _lines(text: str) -> List[str]:
    return [line.strip() for line in (text or "").replace("\r\n", "\n").split("\n") if line.strip()]


def _blocks(text: str) -> List[str]:
    return [part.strip() for part in re.split(r"\n\s*---\s*\n", "\n" + (text or "").replace("\r\n", "\n") + "\n") if part.strip()]


def _form_to_intent(form) -> Dict[str, Any]:
    count = min(int(form["fu_count"]), kbstore.MAX_FOLLOWUPS + 10) if form.get("fu_count", "").isdigit() else 0
    followups = [{
        "label": {"tr": form.get("fu-%d-label_tr" % n, ""), "en": form.get("fu-%d-label_en" % n, "")},
        "patterns": _lines(form.get("fu-%d-patterns" % n, "")),
        "responses": {"tr": _blocks(form.get("fu-%d-resp_tr" % n, "")), "en": _blocks(form.get("fu-%d-resp_en" % n, ""))},
    } for n in range(count)]
    return {
        "tag": form.get("tag", ""), "title": {"tr": form.get("title_tr", ""), "en": form.get("title_en", "")},
        "category": form.get("category") or None, "enabled": form.get("enabled") == "on",
        "patterns": _lines(form.get("patterns", "")), "keywords": _lines(form.get("keywords", "")),
        "responses": {"tr": _blocks(form.get("resp_tr", "")), "en": _blocks(form.get("resp_en", ""))},
        "examples": {"tr": _lines(form.get("ex_tr", "")), "en": _lines(form.get("ex_en", ""))},
        "followups": followups,
    }


def _intent_for_form(intent: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Turn an intent dict (export format) into plain strings for the edit form."""
    j = "\n".join
    intent = intent or {"tag": "", "title": {"tr": "", "en": ""}, "enabled": True, "patterns": [], "keywords": [],
                        "responses": {"tr": [], "en": []}, "examples": {"tr": [], "en": []}, "followups": []}
    return {
        "tag": intent["tag"], "title_tr": intent["title"]["tr"], "title_en": intent["title"]["en"],
        "category": intent.get("category") or "", "enabled": intent.get("enabled", True) is not False,
        "patterns": j(intent["patterns"]), "keywords": j(intent["keywords"]),
        "resp_tr": "\n---\n".join(intent["responses"]["tr"]), "resp_en": "\n---\n".join(intent["responses"]["en"]),
        "ex_tr": j(intent["examples"]["tr"]), "ex_en": j(intent["examples"]["en"]),
        "followups": [{"label_tr": f.get("label", {}).get("tr", ""), "label_en": f.get("label", {}).get("en", ""),
                       "patterns": j(f["patterns"]), "resp_tr": "\n---\n".join(f["responses"]["tr"]),
                       "resp_en": "\n---\n".join(f["responses"]["en"])} for f in intent.get("followups", [])],
    }


def _load_intent(conn: sqlite3.Connection, intent_id: int) -> Optional[Dict[str, Any]]:
    row = conn.execute("SELECT tag FROM intents WHERE id = ?", (intent_id,)).fetchone()
    if row is None:
        return None
    return next((i for i in kbstore.export_data(conn)["intents"] if i["tag"] == row["tag"]), None)


def _render_form(intent_id: Optional[int], values: Dict[str, Any], problems=None, warnings=None, answer=None,
                 question: str = "", status: int = 200):
    conn = _db()
    cats = conn.execute("SELECT slug, title_en FROM categories ORDER BY position, id").fetchall()
    return render_template("admin/intent_form.html", intent_id=intent_id, v=values, problems=problems or [],
                           warnings=warnings or [], answer=answer, question=question, cats=cats,
                           saved=request.args.get("saved")), status


@admin_bp.get("/intents/new")
@admin_required("kb.edit")
def intent_new():
    return _render_form(None, _intent_for_form(None))


@admin_bp.get("/intents/<int:intent_id>")
@admin_required("kb.edit")
def intent_edit(intent_id: int):
    intent = _load_intent(_db(), intent_id)
    if intent is None:
        abort(404)
    return _render_form(intent_id, _intent_for_form(intent))


@admin_bp.post("/intents/save")
@admin_required("kb.edit")
def intent_save():
    """Create or update an intent. ``action=preview`` only validates and answers a test question."""
    conn, form = _db(), request.form
    intent_id = int(form["intent_id"]) if form.get("intent_id", "").isdigit() else None
    raw = _form_to_intent(form)
    values = _intent_for_form({**raw, "enabled": raw["enabled"]})
    values["category"] = raw["category"] or ""
    if form.get("action") == "preview":
        question = form.get("test_question", "").strip()[:300]
        try:
            errors, warnings, kb = kbstore.preview(conn, lambda c: kbstore.save_intent(c, intent_id, raw))
        except kbstore.KnowledgeError as error:
            errors, warnings, kb = error.problems, [], None
        answer = _answer(kb, question) if kb is not None and question else None
        return _render_form(intent_id, values, errors, warnings, answer, question, 200)
    try:
        new_id, warnings = kbstore.publish(
            conn, lambda c: kbstore.save_intent(c, intent_id, raw), g.admin["username"], "save intent " + str(raw.get("tag", "")))
    except kbstore.KnowledgeError as error:
        return _render_form(intent_id, values, error.problems, status=422)
    _record("intent_update" if intent_id else "intent_create", "intent", new_id, raw["tag"])
    return redirect(url_for("admin.intent_edit", intent_id=new_id, saved="1"))


@admin_bp.post("/intents/<int:intent_id>/delete")
@admin_required("kb.edit")
def intent_delete(intent_id: int):
    if request.form.get("confirm") != "yes":
        return redirect(url_for("admin.intent_edit", intent_id=intent_id))
    conn = _db()
    row = conn.execute("SELECT tag FROM intents WHERE id = ?", (intent_id,)).fetchone()
    if row is None:
        abort(404)
    try:
        kbstore.publish(conn, lambda c: kbstore.delete_intent(c, intent_id), g.admin["username"], "delete intent #%d" % intent_id)
    except kbstore.KnowledgeError as error:
        return _render_form(intent_id, _intent_for_form(_load_intent(conn, intent_id)), error.problems, status=422)
    _record("intent_delete", "intent", intent_id, row["tag"])
    return redirect(url_for("admin.intents", done="deleted"))


# ---------------------------------------------------------------- preview

def _answer(kb, question: str) -> Dict[str, Any]:
    bot = Chatbot(kb)
    reply = bot.respond(question)
    return {"text": reply.text, "kind": reply.kind, "intent": reply.intent, "intents": reply.intents,
            "confidence": reply.confidence, "score": round(reply.confidence_score, 2), "language": reply.language,
            "corrected": reply.corrected, "suggestions": reply.suggestions}


@admin_bp.route("/preview", methods=["GET", "POST"])
@admin_required("kb.edit")
def preview_page():
    question = (request.form.get("question", "") if request.method == "POST" else "").strip()[:300]
    answer = _answer(_ctx().knowledge(_db()), question) if question else None
    return render_template("admin/preview.html", question=question, answer=answer)


# ---------------------------------------------------------------- settings

@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required("kb.edit")
def settings():
    conn, problems = _db(), []
    if request.method == "POST":
        form = request.form
        values = {"bot_name": form.get("bot_name", ""), "default_language": form.get("default_language", "tr"),
                  "min_score": form.get("min_score", "1"), "fallbacks_before_help": form.get("fallbacks_before_help", "2"),
                  "typo_tolerance": form.get("typo_tolerance") == "on", "demo_data": form.get("demo_data") == "on"}
        fallback = {"tr": _blocks(form.get("fallback_tr", "")), "en": _blocks(form.get("fallback_en", ""))}
        hints = {"tr": form.get("hint_tr", ""), "en": form.get("hint_en", "")}

        def change(c):
            kbstore.save_settings(c, values)
            kbstore.save_fallbacks(c, fallback, hints)
        try:
            kbstore.publish(conn, change, g.admin["username"], "settings")
            _record("settings_update", "settings")
            return redirect(url_for("admin.settings", done="1"))
        except kbstore.KnowledgeError as error:
            problems = error.problems
    data = kbstore.export_data(conn)
    return render_template("admin/settings.html", d=data, problems=problems, done=request.args.get("done"),
                           fb_tr="\n---\n".join(data["fallback"]["tr"]), fb_en="\n---\n".join(data["fallback"]["en"])), \
        (422 if problems else 200)


# ---------------------------------------------------------------- import / export

@admin_bp.get("/export.json")
@admin_required("kb.edit")
def export_json():
    _record("kb_export", "knowledge_base")
    body = json.dumps(kbstore.export_data(_db()), ensure_ascii=False, indent=2)
    return Response(body, mimetype="application/json", headers={
        "Content-Disposition": "attachment; filename=campusbot-knowledge.json"})


@admin_bp.route("/import", methods=["GET", "POST"])
@admin_required("kb.edit")
def import_page():
    result: Dict[str, Any] = {}
    if request.method == "POST":
        upload = request.files.get("file")
        raw = upload.read(kbstore.MAX_TEXT * 700 + 1) if upload else b""
        data: Any = None
        try:
            if not raw:
                raise ValueError("choose a JSON file")
            if len(raw) > 1_000_000:
                raise ValueError("the file is larger than 1 MB")
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as error:
            result = {"errors": ["not a valid UTF-8 JSON file: " + str(error)[:150]], "warnings": []}
        if data is not None:
            errors, warnings, kb = kbstore.check_data(data)
            result = {"errors": errors, "warnings": warnings}
            if kb is not None:
                current = {i["tag"] for i in kbstore.export_data(_db())["intents"]}
                new = {i.tag for i in kb.intents}
                result["summary"] = {"intents": len(new), "categories": len(kb.categories),
                                     "added": sorted(new - current), "removed": sorted(current - new)}
            if request.form.get("action") == "import" and not errors:
                if request.form.get("confirm") != "yes":
                    result["errors"] = ["tick the box to confirm that the whole knowledge base is replaced"]
                else:
                    kbstore.import_data(_db(), data, True, g.admin["username"], "import file")
                    _record("kb_import", "knowledge_base", "", "%d intents" % len(kb.intents))
                    result["imported"] = True
    return render_template("admin/import.html", result=result)


# ---------------------------------------------------------------- analytics

@admin_bp.get("/analytics")
@admin_required("analytics.view")
def analytics_page():
    conn, ctx = _db(), _ctx()
    try:
        start, end = analytics.parse_range(request.args.get("start"), request.args.get("end"))
        problem = None
    except ValueError as error:
        start, end = analytics.parse_range(None, None)
        problem = str(error)
    data = analytics.summary(conn, start, end, ctx.store_unanswered)
    kb = ctx.knowledge(conn)
    titles = {i.tag: i.title for i in kb.intents}
    cats = {c.slug: c.title for c in kb.categories}
    for row in data["topics"] + data["low_confidence"] + data["feedback_down_topics"]:
        row["title"] = titles.get(row["tag"], {}).get("en", row["tag"])
    for row in data["unanswered_by_context"]:
        row["title"] = cats.get(row["category"], {}).get("en", "(no previous topic)" if not row["category"] else row["category"])
    return render_template("admin/analytics.html", d=data, problem=problem, store_unanswered=ctx.store_unanswered,
                           done=request.args.get("done"))


@admin_bp.get("/analytics.csv")
@admin_required("analytics.view")
def analytics_csv():
    try:
        start, end = analytics.parse_range(request.args.get("start"), request.args.get("end"))
        table = request.args.get("table", "daily")
        body = analytics.to_csv(analytics.summary(_db(), start, end), table)
    except ValueError:
        abort(400)
    _record("analytics_export", "analytics", table)
    return Response(body, mimetype="text/csv", headers={
        "Content-Disposition": "attachment; filename=campusbot-%s-%s_%s.csv" % (table, start, end)})


@admin_bp.post("/analytics/clear")
@admin_required("analytics.clear")
def analytics_clear():
    if request.form.get("confirm") != "yes":
        return redirect(url_for("admin.analytics_page"))
    removed = analytics.clear_all(_db())
    _record("analytics_clear", "analytics", "", "%d events" % removed)
    return redirect(url_for("admin.analytics_page", done="cleared"))


# ---------------------------------------------------------------- audit and account

@admin_bp.get("/audit")
@admin_required("audit.view")
def audit_page():
    conn = _db()
    action = request.args.get("action", "").strip()[:40]
    page = max(1, int(request.args["page"])) if request.args.get("page", "").isdigit() else 1
    where, params = ("WHERE action = ?", [action]) if action else ("", [])
    total = conn.execute("SELECT COUNT(*) FROM audit_events " + where, params).fetchone()[0]
    rows = conn.execute("SELECT * FROM audit_events " + where + " ORDER BY id DESC LIMIT ? OFFSET ?",
                        params + [PAGE_SIZE, (page - 1) * PAGE_SIZE]).fetchall()
    actions = [r[0] for r in conn.execute("SELECT DISTINCT action FROM audit_events ORDER BY action")]
    return render_template("admin/audit.html", rows=rows, action=action, actions=actions, page=page,
                           pages=max(1, -(-total // PAGE_SIZE)), total=total)


@admin_bp.route("/account", methods=["GET", "POST"])
@admin_required
def account():
    problems, done = [], request.args.get("done")
    if request.method == "POST":
        conn = _db()
        row = conn.execute("SELECT password_hash FROM admin_users WHERE id = ?", (g.admin["admin_id"],)).fetchone()
        new, again = request.form.get("new_password", ""), request.form.get("repeat_password", "")
        if not auth.verify_password(row["password_hash"], request.form.get("current_password", "")):
            problems = ["the current password is wrong"]
        elif new != again:
            problems = ["the new passwords do not match"]
        else:
            try:
                auth.set_password(conn, g.admin["admin_id"], new, keep_session=g.admin["key"])
                _record("password_change", "admin", g.admin["admin_id"])
                return redirect(url_for("admin.account", done="1"))
            except auth.AuthError as error:
                problems = error.problems
    return render_template("admin/account.html", problems=problems, done=done), (422 if problems else 200)


@admin_bp.app_template_filter("urlq")
def urlq(value: Any) -> str:
    return quote(str(value), safe="")


from src import admin_extra  # noqa: E402,F401  (registers the V3 pages on admin_bp)
