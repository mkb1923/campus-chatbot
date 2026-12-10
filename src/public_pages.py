"""Public campus service pages: announcements, academic calendar, events, FAQ directory and support requests.

Server-rendered, no JavaScript needed. The language comes from ``?lang=tr|en`` (default tr). Ticket numbers
are random and double as the tracking secret; the pages never show other people's tickets.
"""

from __future__ import annotations

from flask import Blueprint, current_app, render_template, request

from src import campus
from src.webutil import RateLimiter

pub_bp = Blueprint("pub", __name__)

TEXT = {
    "tr": {
        "map": "Kampüs haritası", "map_search": "Yer veya hizmet ara", "map_none": "Eşleşen yer yok.",
        "map_demo": "Bu harita kurgusaldır: gerçek bir kampüsü göstermez, bina yerleri ve saatler örnektir.",
        "announcements": "Duyurular", "calendar": "Akademik takvim", "events": "Etkinlikler", "faq": "Sık sorulan sorular",
        "support": "Destek talebi", "chat": "Sohbete dön", "empty": "Şu an yayında kayıt yok.", "search": "Ara",
        "search_ph": "Soru veya konu ara", "demo": "Bu sayfadaki bilgiler örnek (demo) veridir; gerçek kurum bilgisi değildir.",
        "subject": "Konu", "message": "Mesajınız", "category": "Kategori", "contact": "İletişim (isteğe bağlı)",
        "send": "Gönder", "privacy": "Kişisel veri yazmayın. İletişim alanı isteğe bağlıdır; durumu talep numaranızla takip edebilirsiniz.",
        "track": "Talep takibi", "number": "Talep numarası", "check": "Sorgula", "status": "Durum", "reply": "Yanıt",
        "created": "Oluşturuldu", "not_found": "Bu numarayla bir talep bulunamadı.", "no_reply": "Henüz yanıt yok.",
        "done": "Talebiniz alındı. Numaranızı saklayın:", "wait": "Çok fazla talep gönderdiniz. Lütfen daha sonra tekrar deneyin.",
        "pinned": "Sabit", "place": "Yer", "all_topics": "Tüm konular",
        "cats": {"it": "Bilgi işlem", "facilities": "Tesisler", "academic": "Akademik", "library": "Kütüphane",
                 "suggestion": "Öneri", "other": "Diğer"},
        "states": {"open": "Açık", "in_progress": "İşlemde", "resolved": "Çözüldü", "closed": "Kapatıldı"},
    },
    "en": {
        "map": "Campus map", "map_search": "Search a place or service", "map_none": "No matching place.",
        "map_demo": "This map is fictional: it does not show a real campus; building positions and times are samples.",
        "announcements": "Announcements", "calendar": "Academic calendar", "events": "Events", "faq": "Frequently asked questions",
        "support": "Support request", "chat": "Back to chat", "empty": "Nothing is published right now.", "search": "Search",
        "search_ph": "Search a question or topic", "demo": "The information on this page is sample (demo) data, not real institution data.",
        "subject": "Subject", "message": "Your message", "category": "Category", "contact": "Contact (optional)",
        "send": "Send", "privacy": "Do not write personal data. The contact field is optional; track the request with your number.",
        "track": "Track a request", "number": "Request number", "check": "Check", "status": "Status", "reply": "Reply",
        "created": "Created", "not_found": "No request was found with this number.", "no_reply": "No reply yet.",
        "done": "Your request was received. Keep this number:", "wait": "Too many requests. Please try again later.",
        "pinned": "Pinned", "place": "Place", "all_topics": "All topics",
        "cats": {"it": "IT", "facilities": "Facilities", "academic": "Academic", "library": "Library",
                 "suggestion": "Suggestion", "other": "Other"},
        "states": {"open": "Open", "in_progress": "In progress", "resolved": "Resolved", "closed": "Closed"},
    },
}


def _lang() -> str:
    return "en" if request.args.get("lang", request.form.get("lang", "tr")) == "en" else "tr"


def _render(page: str, **values):
    lang = _lang()
    return render_template("public.html", page=page, lang=lang, t=TEXT[lang], pick=campus.pick, **values)


def _conn():
    return current_app.config["GET_DB"]()


@pub_bp.get("/announcements")
def announcements():
    return _render("announcements", rows=campus.list_rows(_conn(), "announcements", True))


@pub_bp.get("/calendar")
def calendar():
    return _render("calendar", rows=campus.list_rows(_conn(), "calendar", True))


@pub_bp.get("/events")
def events():
    return _render("events", rows=campus.list_rows(_conn(), "events", True))


@pub_bp.get("/map", endpoint="map")
def campus_map():
    return _render("map")


@pub_bp.get("/faq")
def faq():
    query = request.args.get("q", "")[:80]
    return _render("faq", rows=campus.search_faq(_conn(), query), q=query)


@pub_bp.route("/support", methods=["GET", "POST"])
def support():
    conn, lang = _conn(), _lang()
    values = {"found": None, "searched": False, "code": "", "problems": [], "created": None, "form": request.form}
    limiter = current_app.extensions["campus"].ticket_limiter
    if request.method == "POST":
        if limiter.check(request.remote_addr or "unknown"):
            values["problems"] = [TEXT[lang]["wait"]]
            return _render("support", **values), 429
        try:
            values["created"] = campus.create_ticket(conn, request.form.get("category", ""), request.form.get("subject", ""),
                                                     request.form.get("message", ""), request.form.get("contact", ""), lang)
            values["form"] = {}
        except campus.ModuleError as error:
            values["problems"] = error.problems
            return _render("support", **values), 422
    elif request.args.get("code"):
        if current_app.extensions["campus"].lookup_limiter.check(request.remote_addr or "unknown"):
            values["problems"] = [TEXT[lang]["wait"]]
            return _render("support", cats=campus.TICKET_CATEGORIES, **values), 429
        values["searched"], values["code"] = True, request.args["code"][:20]
        values["found"] = campus.ticket_by_code(conn, values["code"])
    return _render("support", cats=campus.TICKET_CATEGORIES, **values)


def make_limiter() -> RateLimiter:
    return RateLimiter(limit=5, window=3600.0)
