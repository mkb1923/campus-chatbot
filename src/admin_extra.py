"""V3 administration pages: users and roles, knowledge-base history, backup / restore, quality dashboard,
campus service modules and support tickets. They use the blueprint, decorators and helpers of ``admin.py``.
Every route names the permission it needs (see ``roles.py``); the check runs on the server.
"""

from __future__ import annotations

import os
import tempfile
from datetime import date, timedelta
from typing import Any, Dict, List

from flask import Response, abort, g, redirect, render_template, request, url_for

from src import auth, backup, campus, kbstore, quality
from src.admin import _ctx, _db, _record, admin_bp, admin_required
from src.roles import ROLES, can

PAGE_SIZE_VERSIONS = 40


def _problems(error: Exception) -> List[str]:
    return list(getattr(error, "problems", None) or [str(error)])


# ---------------------------------------------------------------- users and roles

@admin_bp.route("/users", methods=["GET", "POST"])
@admin_required("users.manage")
def users():
    conn, problems, done = _db(), [], request.args.get("done")
    if request.method == "POST":
        op, uid = request.form.get("op", ""), request.form.get("id", "")
        try:
            target = int(uid) if uid.isdigit() else 0
            if op == "create":
                name = request.form.get("username", "")
                auth.create_admin(conn, name, request.form.get("password", ""), request.form.get("role", ""))
                _record("user_create", "admin", name.strip(), request.form.get("role", ""))
            elif op == "role":
                auth.set_role(conn, target, request.form.get("role", ""))
                _record("user_role", "admin", target, request.form.get("role", ""))
            elif op in ("disable", "enable"):
                auth.set_disabled(conn, target, op == "disable")
                _record("user_" + op, "admin", target)
            elif op == "password":
                auth.set_password(conn, target, request.form.get("new_password", ""))
                _record("user_password_reset", "admin", target)
            else:
                abort(400)
            return redirect(url_for("admin.users", done=op))
        except auth.AuthError as error:
            problems = error.problems
    rows = conn.execute("SELECT id, username, role, disabled, last_login_at, created_at FROM admin_users ORDER BY id").fetchall()
    return render_template("admin/users.html", rows=rows, roles=ROLES, problems=problems, done=done), (422 if problems else 200)


# ---------------------------------------------------------------- knowledge-base history

@admin_bp.get("/versions")
@admin_required("kb.history")
def versions():
    conn = _db()
    rows = kbstore.list_versions(conn)
    compare = request.args.get("id", "")
    diff, selected = None, None
    if compare.isdigit():
        selected = kbstore.get_version(conn, int(compare))
        if selected is None:
            abort(404)
        diff = kbstore.diff_data(selected["data"], kbstore.export_data(conn))
    return render_template("admin/versions.html", rows=rows, selected=selected, diff=diff,
                           current=kbstore.kb_version(conn), done=request.args.get("done"))


@admin_bp.post("/versions/<int:version_id>/rollback")
@admin_required("kb.rollback")
def version_rollback(version_id: int):
    if request.form.get("confirm") != "yes":
        return redirect(url_for("admin.versions", id=version_id))
    try:
        kbstore.rollback_to(_db(), version_id, g.admin["username"])
    except kbstore.KnowledgeError as error:
        return render_template("admin/error.html", title="Rollback failed", message="; ".join(error.problems)), 422
    _record("kb_rollback", "kb_version", version_id)
    return redirect(url_for("admin.versions", done="rollback"))


# ---------------------------------------------------------------- backup / restore

@admin_bp.get("/backup")
@admin_required("backup.manage")
def backup_page():
    return render_template("admin/backup.html", done=request.args.get("done"), problems=[])


@admin_bp.post("/backup/download")
@admin_required("backup.manage")
def backup_download():
    data = backup.make_backup(_db())
    _record("backup_download", "database", "", "%d bytes" % len(data))
    stamp = date.today().strftime("%Y%m%d")
    return Response(data, mimetype="application/vnd.sqlite3",
                    headers={"Content-Disposition": "attachment; filename=campusbot-backup-%s.db" % stamp,
                             "Cache-Control": "no-store"})


@admin_bp.post("/backup/restore")
@admin_required("backup.manage")
def backup_restore():
    upload = request.files.get("file")
    if request.form.get("confirm") != "yes" or upload is None or not upload.filename:
        return render_template("admin/backup.html", done=None, problems=["choose a backup file and tick the confirmation box"]), 422
    fd, name = tempfile.mkstemp(suffix=".db", prefix="campusbot-restore-")
    os.close(fd)
    try:
        upload.save(name)
        try:
            safety = backup.restore(_db(), str(_ctx().db_path), name)
        except backup.BackupError as error:
            return render_template("admin/backup.html", done=None, problems=error.problems), 422
    finally:
        backup._remove(name)
    _ctx().invalidate()                                        # reload the knowledge base on the next request
    response = redirect(url_for("admin.login"))
    response.delete_cookie("cb_admin", path="/admin")
    auth.audit(_db(), None, g.admin["username"], "backup_restore", "database", "", os.path.basename(safety))
    return response


# ---------------------------------------------------------------- quality dashboard

@admin_bp.route("/quality", methods=["GET", "POST"])
@admin_required("quality.view")
def quality_page():
    conn, ctx = _db(), _ctx()
    if request.method == "POST":
        if not auth_can("quality.run"):
            abort(403, description="permission")
        kb = ctx.knowledge(conn)
        result = quality.run_benchmarks(conn, kb, kbstore.kb_version(conn), g.admin["username"])
        _record("benchmark_run", "quality", "", "%d/%d" % (result["dev"]["correct"], result["dev"]["total"]))
        return redirect(url_for("admin.quality_page", done="1"))
    kb = ctx.knowledge(conn)
    since = (date.today() - timedelta(days=30)).isoformat()
    return render_template("admin/quality.html", health=quality.kb_health(kb), result=quality.last_benchmark(conn),
                           runtime=quality.runtime_stats(conn, since), current=kbstore.kb_version(conn),
                           done=request.args.get("done"))


def auth_can(permission: str) -> bool:
    return can(g.admin["role"], permission)


# ---------------------------------------------------------------- campus service modules

_TITLES = {"announcements": "Announcements", "calendar": "Academic calendar", "events": "Events", "faq": "FAQ directory"}


def _module_page(module: str):
    conn, problems, values, edit_id = _db(), [], {}, None
    if request.method == "POST":
        op = request.form.get("op", "")
        rid = request.form.get("id", "")
        rid_int = int(rid) if rid.isdigit() else None
        try:
            if op == "delete":
                campus.delete_row(conn, module, rid_int or 0)
                _record("module_delete", module, rid_int or "")
            elif op in ("create", "save"):
                clean = campus.clean(module, request.form)
                saved = campus.save_row(conn, module, rid_int if op == "save" else None, clean)
                _record("module_" + op, module, saved)
            else:
                abort(400)
            return redirect(url_for("admin." + module, done=op))
        except campus.ModuleError as error:
            problems, values = _problems(error), request.form
            edit_id = rid_int
    elif request.args.get("edit", "").isdigit():
        row = campus.get_row(conn, module, int(request.args["edit"]))
        if row is None:
            abort(404)
        values, edit_id = dict(row), row["id"]
    return render_template("admin/module.html", module=module, title=_TITLES[module], spec=campus.MODULES[module],
                           rows=campus.list_rows(conn, module), problems=problems, values=values, edit_id=edit_id,
                           done=request.args.get("done")), (422 if problems else 200)


def _register_module(module: str) -> None:
    def view():
        return _module_page(module)
    view.__name__ = module
    admin_bp.add_url_rule("/" + module, endpoint=module, view_func=admin_required("modules.edit")(view),
                          methods=["GET", "POST"])


for _name in campus.MODULES:
    _register_module(_name)


# ---------------------------------------------------------------- support tickets

@admin_bp.get("/tickets")
@admin_required("tickets.manage")
def tickets():
    status = request.args.get("status", "")
    conn = _db()
    if status in campus.TICKET_STATUSES:
        rows = conn.execute("SELECT * FROM tickets WHERE status = ? ORDER BY id DESC LIMIT 200", (status,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM tickets ORDER BY id DESC LIMIT 200").fetchall()
    counts: Dict[str, Any] = {r["status"]: r["n"] for r in conn.execute("SELECT status, COUNT(*) AS n FROM tickets GROUP BY status")}
    return render_template("admin/tickets.html", rows=rows, status=status, counts=counts, statuses=campus.TICKET_STATUSES,
                           done=request.args.get("done"))


@admin_bp.post("/tickets/<int:ticket_id>")
@admin_required("tickets.manage")
def ticket_update(ticket_id: int):
    try:
        campus.update_ticket(_db(), ticket_id, request.form.get("status", ""), request.form.get("reply", ""))
    except campus.ModuleError as error:
        return render_template("admin/error.html", title="Ticket not saved", message="; ".join(error.problems)), 422
    _record("ticket_update", "ticket", ticket_id, request.form.get("status", ""))
    return redirect(url_for("admin.tickets", done="1", status=request.form.get("filter", "")))

