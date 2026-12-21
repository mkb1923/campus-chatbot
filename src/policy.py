"""Closed topic vocabulary and extractive answers. No generator owns the reply."""

import os
import re
import unicodedata
from datetime import date
from difflib import get_close_matches
from pathlib import Path
from urllib.parse import urlsplit

from src import adviser

KEYS = [
    "code",
    "name",
    "new",
    "search",
    "ask",
    "welcome",
    "library",
    "exams",
    "aid",
    "hello",
    "greet",
    "redirect",
    "missing",
    "conflict",
    "clarify",
    "source",
    "save",
    "send",
    "settings",
    "delete",
    "rename",
    "copy",
    "retry",
    "listen",
    "speak",
    "yes",
    "no",
    "error",
    "location",
    "hours",
]
LANG = {}
for line in (Path(__file__).resolve().parents[1] / "data/locales.txt").read_text(encoding="utf8").splitlines():
    fields = line.split("|")
    if len(fields) != len(KEYS):
        raise ValueError(fields[0])
    LANG[fields[0]] = dict(zip(KEYS, fields))


def normalize(s):
    s = unicodedata.normalize("NFKD", s.casefold().replace("ı", "i"))
    return " ".join(
        re.findall(
            r"[^\W_]+", unicodedata.normalize("NFC", "".join(c for c in s if unicodedata.category(c) != "Mn" or c in ("\u3099", "\u309a")))
        )
    )


TOPICS = {
    "exam_results": "exam results|sınav sonuçları|notlarım",
    "double_major": "double major|çift anadal|çap",
    "diploma_pickup": "diploma|diplomam",
    "study_rooms": "study room|study rooms|çalışma odası",
    "campus_security": "campus security|kampüs güvenliği",
    "transport": "campus parking|otopark",
    "lost_found": "lost and found|kayıp eşya",
    "student_email": "student email|öğrenci epostası",
    "course_information": "course catalogue|course catalog|ders kataloğu",
    "library_borrow": "borrow books|borrow a book|kitap ödünç|ödünç kitap",
    "library_hours": "library|libraries|kütüphane|kütüphanenin|kütüphaneye|kütüphanemiz|kütüphanede|kütüphanesi",
    "exams": "exams|exam|finals|final|sınav|sınavlar|sınavları|finaller|vize",
    "scholarships": "scholarship|burs|bursu|burslar|financial aid",
    "internships": "internship|internships|staj|stajı|staja|stajım|stajda|zorunlu staj",
    "exchange_programs": "erasmus|exchange program|student exchange|değişim programı",
    "graduation_requirements": "graduation|graduate|mezuniyet|mezun",
    "student_affairs": "student affairs|registrar|öğrenci işleri|öğrenci işlerine",
    "registration": "course registration|registration|enrolment|enrollment|ders kaydı|ders kayıtları|kayıt",
    "department_transfer": "change my department|change majors|department transfer|yatay geçiş|bölüm değiştirme|bölümümü değiştirebilir",
    "engineering": "engineering faculty|faculty of engineering|mühendislik fakültesi",
    "transcript": "transcript|transkript|not dökümü",
    "prerequisites": "prerequisite|prerequisites|ön koşul|önkoşul",
    "academic_calendar": "academic calendar|akademik takvim",
    "health_center": "health centre|health center|campus clinic|revir|sağlık merkezi",
    "printing": "print|printing|çıktı|yazıcı",
    "cafeteria_hours": "cafeteria|dining hall|yemekhane",
    "shuttle": "shuttle|campus bus|ring|servis",
    "wifi": "wifi|eduroam|kampüs interneti",
    "dormitory": "dorm|dormitory|yurt",
    "tuition_payment": "tuition|öğrenim ücreti",
    "campus_map": "campus map|kampüs haritası",
    "announcements": "announcements|duyurular",
    "password_reset": "student password|obs şifresi",
    "student_id_card": "student id|öğrenci kartı",
    "course_withdrawal": "course withdrawal|drop a course|dersten çekilme",
    "accessibility": "accessible entrance|accessibility|engelsiz kampüs",
    "clubs": "student clubs|öğrenci kulüpleri",
    "sports_center": "gym|sports centre|sports center|spor salonu",
}
FACETS = {
    "hours": "opening times|açılış|çalışma saatleri|open|opens|opening|closes|close|hours|time|"
    "saatleri|saat|kaçta|açık|açılıyor|kapanıyor|kapalı",
    "location": "locate|wo|où|dónde|onde|где|أين|在哪里|どこ|location|where|address|nerede|nerde|konumu|adresi",
    "date": "when|dates|date|deadline|schedule|ne zaman|tarihi|tarihleri|takvimi",
    "cost": "cost|price|fee|fees|how much|ücret|ücreti|fiyatı|kaç tl|ne kadar",
    "documents": "documents|paperwork|forms|belgeler|evraklar|belge|evrak",
    "contact": "contact|email|phone|iletişim|telefon|ulaşabilirim",
    "overview": "",
    "weekend": "weekend|weekends|saturday|sunday|hafta sonu|cumartesi|pazar",
}


def lexicon(groups):
    return {normalize(word): key for key, words in groups.items() for word in words.split("|") if word}


TERMS = lexicon(TOPICS)
DETAIL = lexicon(FACETS)
GREET = set(["hi", "hey", "selam", "merhaba", "thanks", "teşekkürler", "sagol", "ok", "tamam", "yardım", "help"])
GREET.update(
    normalize(g)
    for g in [
        "guten tag",
        "salut",
        "buenos días",
        "bom dia",
        "здравствуйте",
        "您好",
        "こんばんは",
        "السلام عليكم",
        "أهلاً",
        "شكرا",
        "谢谢",
        "ありがとう",
        "danke",
        "merci",
        "gracias",
        "obrigado",
        "спасибо",
    ]
)
GREET.update(["thank you", "tesekkurler", "tesekkur ederim", "how are you", "nasilsin", "yardim", "günaydın", "gunaydin"])
for loc in LANG.values():
    GREET.add(normalize(loc["hello"]))
    for key, topic in zip(("library", "exams", "aid"), ("library_hours", "exams", "scholarships")):
        TERMS[normalize(loc[key])] = topic
    for key in ("hours", "location"):
        DETAIL[normalize(loc[key])] = key

FILL = set(
    [
        "how",
        "do",
        "does",
        "are",
        "is",
        "the",
        "a",
        "an",
        "can",
        "could",
        "i",
        "you",
        "please",
        "me",
        "tell",
        "my",
        "to",
        "at",
        "on",
        "in",
        "about",
        "of",
        "for",
        "from",
        "it",
        "and",
        "what",
        "which",
        "find",
        "get",
        "obtain",
        "request",
        "need",
        "needed",
        "required",
        "requirements",
        "apply",
        "application",
        "change",
        "start",
        "begin",
        "ends",
        "end",
        "will",
        "be",
        "there",
        "if",
        "fail",
        "happens",
        "with",
        "available",
        "give",
        "us",
        "information",
        "show",
        "like",
        "would",
        "know",
        "want",
        "campus",
        "university",
        "student",
        "this",
        "that",
        "also",
        "then",
        "ne",
        "nasıl",
        "nereden",
        "alabilirim",
        "gerekiyor",
        "gerekli",
        "için",
        "hangi",
        "lazım",
        "başvuru",
        "başvurabilirim",
        "yapabilirim",
        "yaparım",
        "yapılıyor",
        "yapılır",
        "başlar",
        "başlıyor",
        "zaman",
        "var",
        "mı",
        "mi",
        "mu",
        "mü",
        "bir",
        "ve",
        "peki",
        "ya",
        "da",
        "de",
        "lütfen",
        "bana",
        "bilgi",
        "verir",
        "misin",
        "istiyorum",
        "öğrenmek",
        "şartları",
        "nelerdir",
        "nedir",
        "üniversite",
        "kampüs",
        "kampüste",
        "bugün",
        "saatlerde",
        "görmek",
        "ulaşırım",
        "miyim",
        "oluyor",
    ]
)
FILL.update(
    [
        "ist",
        "die",
        "der",
        "la",
        "le",
        "l",
        "se",
        "trouve",
        "está",
        "fica",
        "a",
        "fica",
        "находится",
        "هل",
        "の",
        "は",
        "there",
        "could",
        "tell",
        "me",
        "about",
        "acaba",
        "başvurusu",
        "başvuruları",
        "başvurmak",
        "başvurabilirim",
        "başvurulur",
        "could",
        "kindly",
        "yapmam",
        "hangi",
        "lazım",
        "gerekli",
        "belgeleri",
        "konusunda",
    ]
)
FILL = {normalize(w) for w in FILL}
VOCAB = {w for w in TERMS if len(w) >= 6 and " " not in w}


def classify(message, strict=True):
    if strict and len(message) > 300:
        return [], set(), False
    if strict and re.search(r"[<>{}\[\]=+/*\\@#]|[\u200b-\u200f\u202a-\u202e\u2066-\u2069]", message):
        return [], set(), False
    s = normalize(message)
    for word in ("图书馆", "図書館", "奖学金", "奨学金", "考试", "試験"):
        s = s.replace(word, word + " ")
    s = s.replace("はどこですか", "どこ").replace("はどこ", "どこ").replace("の開館時間", "開館時間").replace("の場所", "場所")
    words = s.split()
    topics = []
    facets = set()
    corrected = False
    i = 0
    while i < len(words):
        for n in range(min(4, len(words) - i), 0, -1):
            phrase = " ".join(words[i : i + n])
            if phrase in TERMS or phrase in DETAIL:
                if phrase in TERMS:
                    topics.append(TERMS[phrase])
                else:
                    facets.add(DETAIL[phrase])
                i += n
                break
        else:
            word = words[i]
            i += 1
            if not strict or word in FILL or word in GREET:
                continue
            match = get_close_matches(word, VOCAB, n=1, cutoff=0.83) if 5 <= len(word) <= 24 else []
            if not match:
                return [], set(), False
            topics.append(TERMS[match[0]])
            corrected = True
    if "weekend" in facets:
        facets.discard("hours")
    return list(dict.fromkeys(topics)), facets, corrected


def allowed_hosts():
    return {v.strip().lower() for v in os.getenv("CAMPUS_SOURCE_HOSTS", "").split(",") if v.strip()}


def lookup(conn, topic, lang, facet, message, hosts=None):
    hosts = allowed_hosts() if hosts is None else hosts
    rows = [
        r
        for r in conn.execute(
            """SELECT * FROM evidence JOIN passages ON doc=id WHERE lang=? AND topic=?
        AND facet=? AND status='live' AND approved=1 AND expires>? ORDER BY id DESC""",
            (lang, topic, facet, date.today().isoformat()),
        )
        if urlsplit(r["url"]).hostname in hosts
    ]
    if not rows:
        return "missing", None
    if len({r["body"] for r in rows}) > 1:
        return "conflict", None
    words = set(normalize(message).split()) - FILL
    best = max(rows, key=lambda r: len(words.intersection(normalize(r["title"]).split())))
    return "answer", {key: best[key] for key in ("id", "title", "locator", "body", "url", "revision", "expires", "topic", "facet")}


def answer(conn, message, lang, previous=None):
    loc = LANG[lang]
    message = re.sub(r"(?i)\b(?:numaram|student id number)\s+\d{6,12}\b", "", message)
    topics, facets, corrected = classify(message)
    if facets == {"date", "hours"}:
        facets.remove("date")
    follow = not topics and bool(facets) and previous in TOPICS
    if follow:
        topics = [previous]

    def result(code, sources=None):
        sources = sources or []
        intent = topics[0] if len(topics) == 1 else None
        kind = {"answer": "followup" if follow else "answer", "greet": "greeting", "clarify": "clarify"}.get(code, "fallback")
        suggestions = [loc["library"], loc["exams"], loc["aid"]]
        if intent:
            options = [k for k in ("location", "hours") if k not in facets and lookup(conn, intent, lang, k, message)[0] == "answer"]
            if options:
                suggestions = [loc[k] for k in adviser.order(intent, options)]
        return dict(
            text="\n\n".join(s["body"] for s in sources) if sources else loc[code],
            sources=sources,
            kind=kind,
            reason=code,
            intent=intent,
            intents=topics,
            category=intent,
            topic_title=intent,
            language=lang,
            confidence="reviewed" if sources else "none",
            confidence_score=float(bool(sources)),
            corrected=corrected,
            suggestions=suggestions,
        )

    if normalize(message) in GREET:
        return result("greet")
    if not topics:
        return result("clarify" if facets == {"hours"} else "redirect")
    if len(topics) > 2 or len(facets) > 1:
        return result("clarify")
    sources = []
    for topic in topics:
        code, source = lookup(conn, topic, lang, next(iter(facets), "overview"), message)
        if not source:
            return result(code)
        sources.append(source)
    return result("answer", sources)
