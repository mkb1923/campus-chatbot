"""Editorial workflow, isolated from the V4 training examples."""

import sqlite3

from flask import Blueprint, current_app, redirect, render_template, request

from src import evidence, policy
from src.admin import _record, admin_required

documents = Blueprint("documents", __name__)


@documents.route("/admin/documents", methods=["GET", "POST"])
@admin_required("kb.edit")
def manage():
    conn = current_app.config["GET_DB"]()
    from src.uskudar import CAT, HOSTS

    edition = current_app.config["USKUDAR"]
    hosts = HOSTS if edition else policy.allowed_hosts()
    topics = CAT if edition else policy.TOPICS
    problem = None
    doc = request.args.get("id", type=int)
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "stage":
                upload = request.files["file"]
                parts = evidence.extract(upload.filename, upload.read(1000001))
                if edition and (request.form.get("topic") not in topics or request.form.get("facet") != "overview"):
                    raise ValueError
                doc = evidence.stage(conn, request.form, parts, topics)
            elif action == "publish" and request.form.get("review") == "yes":
                evidence.publish(conn, doc, int(request.form.get("index", "")), hosts, edition)
            elif edition and action == "ack" and doc and request.form.get("review") == "yes":
                row = conn.execute("SELECT url FROM evidence WHERE id=?", (doc,)).fetchone()
                if not row:
                    raise ValueError
                key = "check:" + row["url"]
                prev = conn.execute("SELECT value FROM uu_meta WHERE key=?", (key,)).fetchone()
                if not prev:
                    raise ValueError
                _, status, stamp, new = prev[0].split("|")
                if status != "changed" or new != request.form.get("version"):
                    raise ValueError
                conn.execute("UPDATE uu_meta SET value=? WHERE key=? AND value=?", ("|".join((new, "reviewed", stamp, new)), key, prev[0]))
            elif action == "delete" and doc:
                conn.execute("DELETE FROM evidence WHERE id=?", (doc,))
            else:
                raise ValueError("Check review confirmation")
            _record("evidence." + action, "evidence", doc)
            return redirect("/admin/documents" + (f"?id={doc}" if action != "delete" else ""))
        except (ValueError, sqlite3.IntegrityError, KeyError, OverflowError):
            problem = "Check the file, duplicate content, topic, approved host, expiry and review selection."
    offset = min(max(request.args.get("offset", 0, type=int), 0), 1000000)
    rows = conn.execute("SELECT * FROM evidence ORDER BY id DESC LIMIT 51 OFFSET ?", (offset,)).fetchall()
    item = conn.execute("SELECT * FROM evidence WHERE id=?", (doc,)).fetchone()
    passages = conn.execute("SELECT * FROM passages WHERE doc=? ORDER BY ordinal", (doc,)).fetchall()
    checks = {r[0][6:]: r[1].split("|") for r in conn.execute("SELECT key,value FROM uu_meta WHERE key LIKE 'check:%'")} if edition else {}
    gaps = []
    if edition:
        gaps = conn.execute("""SELECT intent_tag,COUNT(*) n FROM chat_events
        WHERE kind='fallback' GROUP BY intent_tag ORDER BY n DESC LIMIT 8""").fetchall()
    return render_template(
        "admin/documents.html",
        rows=rows,
        checks=checks,
        gaps=gaps,
        doc=item,
        parts=passages,
        topics=sorted(topics),
        facets=["overview"] if edition else sorted(policy.FACETS),
        languages=policy.LANG,
        problem=problem,
        offset=offset,
        hosts=sorted(hosts),
    ), 422 if problem else 200
