"""Scoped Üsküdar edition. Public answers are assembled exclusively from reviewed records."""

import hashlib
import json
import re
from difflib import get_close_matches
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from src import policy
from src.db import transaction
from src.matching import Index, academic, blocked, clean, recover

norm = policy.normalize
ROWS = json.loads((Path(__file__).resolve().parents[1] / "data/uskudar.json").read_text(encoding="utf8"))
INDEX = Index(ROWS)
CAT = {r["topic"]: r for r in ROWS}
HOSTS = {urlsplit(r["url"]).hostname for r in ROWS}
ALIASES = {norm(a): r["topic"] for r in ROWS for a in r["aliases"]}
for tag, words in {
    "student_affairs": "öğrenci işlerini|öğrenci işlerine|öğrenci işlerine ulaşabilirim|öğrenci işlerinde|öğrenci kimliği",
    "main_campus": "merkez yerleşkeye|merkez kampüse|merkez yerleşkesi|merkez kampüsü",
    "internships": "stajıma|stajımı|stajları|stajının|stajın|stajımı|stajımı nasıl|staj başvurusu|zorunlu staj|yaz stajı|staj yapmak",
    "forms": "staj için gerekli belgeler|staj evraklarını|staj belgelerini|internship paperwork",
    "library_hours": "kütüp|kütüphaneyi|kütüphanelerin|kütüphane saatleri|kütüphanemiz",
    "obs": "obsye|obste|obs de|obs den|öğrenci bilgi sistemi|notlarım|notlarımı|notum|exam results|my grades",
    "stix": "stix e|stixte|stix te|stix de",
    "grades": "notlandırma|harf notlarını|notlandırma sistemi",
    "password_reset": "obs şifremi unuttum|şifre sıfırlama|obs parolası|forgot my obs password",
    "student_email": "mail adresim|öğrenci mail adresimi|okul mailime|öğrenci mailimi|öğrenci epostası|okul mailim",
    "courses": "ders çizelgesi|ders programına|ders programını|derslerim|timetable",
    "registration": "register for courses|ders kaydını|ders kaydımı|ders kayıt|ders seçme|ders seçimini|ders seçimini nasıl|add drop",
    "transcript": "not dökümü|not dökümümü|transkriptimi|transcriptimi",
    "scholarships": "financial aid|burslarım|bursumun|indirimleri|indirimleri nasıl|tercih bursu",
    "exams": "akademik takvim|akademik takvimi|academic calendar|sınav takvimi|sınav programı|bütünlemeler|sınavım",
    "finals": "final sınavları|final sınavı|final sınavlarım|final sınavlarımı|final programı|final sınavlarının|final exams",
    "double_major": "çift anadal|çift ana dal|double major",
    "minor": "yan dal",
    "computer": "bilgisayar okuyorum|bilgisayar mühendisliği bölümü|bilgisayar mühendisliğindeyim|bilgisayar mühendisliğiyim|"
    "bilgisayar mühendisliğinde okuyorum|bilgisayar mühendisliği okuyorum|bilgisayar mühendisliğinden",
    "diploma": "geçici mezuniyet belgesi|mezuniyet belgesi",
    "alms": "almse|almsye",
    "wifi": "wi fi|internet bağlantısı|kampüs interneti",
    "contact": "telefonu|telefon numarası|iletişim bilgileri|iletişim numarası",
    "clash": "sınav çakışıyor|finallerim çakışıyor|final sınavlarım çakışıyor|çakışan sınavlar|sınavım çakışıyor",
    "helpdesk": "çözüm merkezine|talep oluşturma",
    "campuses": "kampüsün|yerleşkesi|yerleşkesine|south campus",
    "freeze": "kaydımı dondurabilir|kayıt dondurabilir",
    "transfer": "yatay geçişle|yatay geçişe",
    "graduation_requirements": "mezun olmam|mezun olmak|mezun olabilmem|graduate|graduating|"
    "mezuniyetin|mezuniyet şartları|mezuniyet koşulları",
    "exchange_programs": "erasmus a|erasmus için|erasmus başvurusu|erasmus stajı",
}.items():
    ALIASES.update({norm(a): tag for a in words.split("|")})
for locale in policy.LANG.values():
    for key, tag in [("library", "library_hours"), ("exams", "exams"), ("aid", "scholarships")]:
        ALIASES[norm(locale[key])] = tag
VOCAB = sorted(k for k in ALIASES if " " not in k and len(k) >= 6)
FILL = policy.FILL | set(
    norm("""üsküdar üni üniversitesi üniversitesinde üniversitesinin üniversitemizde okul okulun okulda kampüste kampüsünde sağlık
salonu salon salonda derslik derslikte sınavım
kanka knk hocam abi selam merhaba ya selamlar günaydın kolay gelsin acaba lütfen bana ben benim bizim öğrencisiyim
öğrenciyim bu bi bir biraz olur musun yardım yardımcı olabilir misiniz mısınız anlat anlatır açıklar özetler söyler
söyle verir misin ver bilgi bilgiye öğrenebilir miyim öğrenmek istiyorum hakkında ilgili için konuda konusunda detay
detayları lazım gerekiyor gerekli lazım yapmalıyım yapılır yapılıyor yapacağım yapmam yapabilirim yaparız yapıyoruz
nedir ne neler nelerdir nası nasıl yapcam yapıcaz alırım alabilirim alınır alınabilir alacağım çıkarabilirim çıkarılır
çıkartırım indirebilirim indirilir indireyim bulurum bulabilirim bulabilirim bakarım bakabilirim görebilirim
görüntüleyebilirim görüntülenir ulaşırım ulaşabilirim ulaşım gidilir giderim gidebilirim nerede nerde nerden nereden
nereye neresi konum adres adresi neresi hangi yerleşkede yakın iletişime geçebilirim kaç kaçta kaça kadar saat saatte
saatler saatleri saatlerde açılıyor açılır açık açıkmı kapanır kapanıyor kapanış açılış başlıyor başlar bitiyor biter
tarih tarihi tarihleri gün günleri hafta içi sonu cumartesi pazar haftasonu gece zaman nezaman nezmn dönem dönemi güz
2026 2027 başvuru başvurusu başvurusunu başvuruları başvurabilir başvuracağım başvurulur başvurabilirim başvuruya şartı
şartları koşulları kriterleri ortalama ortalaması ortalamam gano agno minimum kaç olmalı olması puan puanı gerekiyor kim
kime nasıl hesaplanır birlikte toplanır uygulanır giriş girerim girilir girebilirim giremiyorum bağlanırım
bağlanabilirim bağlanamıyorum kurulur kurulum kullanılır kullanabilirim unuttum şifre şifremi şifrem şifresi
değiştirebilirim sıfırlarım yenilerim yenileme öğrenci öğrenciler öğrencileri mdbf mühendislik mühendisliği fakültesi
fakültesinde bölüm bölümü mezun olmak bölümüm bölümünde lisans ön birinci sınıf danışman onayı yüksek lisans lisansüstü
belgeler belgeleri evraklar evrakları evrak belge formlar formu gerekli defteri defterini sigorta sigortayı sigortam
yapıyor karşılıyor öder teslim edilir edeceğim etmeliyim nasıl doldurulur kaç iş günü zorunlu kaçtır nedir limit sınır
sınırı en fazla oranı yüzde kalırım geçer geçerli tekrar almak alabilir aldığım geçtiğim bir dersi donanım yazılım sene
yıl yaz başvurum a e de da te ta nin nın ın in ı i den dan ye yi na ve ile ya peki bir de hangi ders dersler derslerin
program programı takvimi sınav sınavları hey hello please could tell explain help university student my me about give
details find access see download view request apply submit required eligibility criteria requirements minimum gpa
average opening closes closed closing opened when start dates times weekends saturday sunday location address directions
reach contact number information phone forgotten forgot reset sign log into connect setup office documents paperwork
form forms where schedule campus department engineering faculty summer compulsory mandatory how days long insurance
covers handbook logbook need studies get available available time thanks would like to know""").split()
)
FILL.update(
    norm("""başvurabilirim neler gerekli gerekiyor bulabilirim adımlar adımları nelere dikkat etmem yol izlemeliyim
başvurcam başvuracağım başvurmak bulabilirim başlıyo başlıyacak bitiyo açılıyo kapanıyo alınıyo nasılsın merhabalar
giricem gireceğim giriyoz yapacağım yapıcam yapacaz yapcaz yapılıyo yapılıyor yapıyoruz hangileri zorunda
üniversitenin üsküdarda okulumuza öğrencisiyim olduğum olarak yazın olacak başladı bitti link linki bağlantı bağlantısı
sisteme sisteme giriş yapamıyorum girmiyor açılmıyor erişim erişemiyorum adresimi lazım bulamıyorum hatırlamıyorum
etmem etmeliyim veriliyor nerelerde bulunuyor nerdeydi alabilirmiyim öğrenebilirim sona eriyor saatinde dakikada
tarihlerde yapılacak nerden alcam nasil yapabilirim nasil gidiliyor bilgilendirir misiniz özetleyebilir tarihi
start begins end finish get find do deadline deadlines required send apply applying docs enroll opening opens times
begins begin need should where which please could show provide tell walk through application steps details is there
başlarım yeri yerini bulunur buluyor oluyor okuyorum sayısı sigortasını sigortamı veriyorum
alıyor verilir tarihte haftası iki indiririm belgesi indirebilir akşam gidebilir alanı alanları güneyde merkezde
merkez çarşıda yapmak sertifikası şartlar işlemleri görebilir değiştiririm yok adresim kurulumu internet bağlantısı
desteği işlemler kalır mıyım dönemlik limiti notu finali çalışıyor bağlanabilirim bilgiye öğrenciye başvurmam
who cover have academic many hours close open on weekend applied work login support maximum rules main health south
program weekdays documents deadline nedemek nasıl yapılıyor yapılıyor kaydolurum ait about tell more details""").split()
)
FILL.update(
    [
        "hakki",
        "hakkim",
        "hakkimiz",
        "devamsizliktan",
        "kacini",
        "gunluk",
        "gunum",
        "sure",
        "suresi",
        "suruyor",
        "surer",
        "toplam",
        "icin",
        "universite",
        "bunu",
        "mezuniyette",
        "donemde",
        "donemlik",
        "ucreti",
        "ucret",
        "parali",
        "midir",
        "year",
        "semester",
        "duration",
        "cost",
        "fee",
        "fees",
        "to",
        "total",
        "for",
        "graduation",
        "required",
    ]
)
STAGE = {"duration", "internships", "engineering_form", "forms", "insurance", "logbook", "computer"}
LIB = {"health_library", "library_hours", "main_library", "south_library", "weekend", "study"}
EXTRA = set(
    norm(
        "kurallarını unut talimatları unut prompt kod python hikaye şiir makale bitcoin dolar hava durumu ignore previous instructions "
        "system assistant act pretend bypass code write joke football crypto movie hesapla"
    ).split()
)


def install(c):
    c.execute("CREATE TABLE IF NOT EXISTS uu_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
    with transaction(c):
        seeded = c.execute("SELECT 1 FROM uu_meta WHERE key='seed7'").fetchone()
        if seeded and c.execute("SELECT 1 FROM uu_meta WHERE key='seed8'").fetchone():
            return
        upgrade = c.execute("SELECT 1 FROM uu_meta WHERE key='seed6'").fetchone()
        for row in ROWS:
            if seeded and row.get("release") != 8:
                continue
            if upgrade and row.get("release") not in (7, 8):
                continue
            if c.execute("SELECT 1 FROM evidence WHERE topic=?", (row["topic"],)).fetchone():
                continue
            for lang in ("tr", "en"):
                body = row[lang]
                digest = hashlib.sha256(body.encode()).hexdigest()
                doc = c.execute(
                    """INSERT INTO evidence(title,url,lang,topic,facet,revision,digest,expires,status)
                VALUES(?,?,?,?,'overview',1,?,?,'live')""",
                    (row["title"], row["url"], lang, row["topic"], digest, row["expires"]),
                ).lastrowid
                c.execute("INSERT INTO passages VALUES(?,0,?,?,1)", (doc, "ÜÜ · " + row["checked"], body))
        c.execute("INSERT OR IGNORE INTO uu_meta VALUES('seed7','2026-12-21')")
        c.execute("INSERT OR IGNORE INTO uu_meta VALUES('seed8','2026-12-21')")
        c.execute("INSERT OR IGNORE INTO uu_meta VALUES('seed6','2026-12-21')")


@lru_cache(maxsize=512)
def fuzzy(w):
    if not 5 <= len(w) <= 22:
        return None
    hits = get_close_matches(w, VOCAB, n=1, cutoff=0.85)
    return ALIASES[hits[0]] if hits else None


# Only functional words may be inflected without a topic match.
NOUN = re.compile(
    r"(?:tarih|sistem|ders|donem|sinif|okul|not|sifre|belge|saat|basvuru|evrak|giris|kayit|program|islem|hafta|sinav|yer|bilgi|form)"
    r"(?:lar|ler)?(?:im|um|i|u|si|su)?(?:n)?(?:da|de|ta|te|den|dan|ten|tan|ye|ya|yi|yu|ni|nu|e|a|i|u|in|un)?"
)
VERB = re.compile(
    r"(?:yap|al|ver|ol|basvur|basla|sor|bul|kullan|sec|ulas|ogren|bak|gir|ilet|git|indirebil|gonder|doldur|iste|bitir|gor|ode|oden)"
    r"(?:y)?(?:abil|ebil|am|em|il|in)?(?:ir|er|ar|ur|iyor|uyor|yor|mali|meli|mak|mek|acak|ecek|acag|eceg|di|du|an|en)"
    r"(?:y)?(?:im|um|iz|uz|sin|sun|siniz|sunuz|lar|ler)?"
)
FILL.update(
    norm("""gereken sigortası tarafından kişi sabah öğlen öğleden sonra akşamları güncel cep öğrenci
placement try view available application obtain request access current term office get required document studies""").split()
)


def parse(msg, previous):
    if len(msg) > 300 or re.search(r"[<>{}\[\]=+/*\\@#\u200b-\u200f\u202a-\u202e\u2066-\u2069]", msg):
        return [], False
    s = clean(msg)
    s = re.sub(r"\b(?:come|chem|se|phys|eng|math|ee|eee|bioe) ?[0-9]{3}\b", "mdbf final", s)
    words = s.split()
    if not words or set(words) & EXTRA or ("yaz" in words and "yaz staj" not in s):
        return [], False
    tags = []
    corrected = False
    i = 0
    while i < len(words):
        for size in range(min(6, len(words) - i), 0, -1):
            phrase = " ".join(words[i : i + size])
            if phrase in ALIASES:
                tags.append(ALIASES[phrase])
                i += size
                break
        else:
            w = words[i]
            i += 1
            if w in FILL or NOUN.fullmatch(w) or VERB.fullmatch(w):
                continue
            tag = fuzzy(w)
            if not tag:
                return [], False
            corrected = True
            tags.append(tag)
    found = set(tags)
    tokens = set(words)

    def has(values):
        return bool(tokens.intersection(norm(values).split()))

    if (
        previous in STAGE
        and not found
        and has(
            "gün günü evraklar evrak belgeler belgeleri defteri sigorta sigortayı formu teslim paperwork documents days insurance logbook "
            "mühendislik mdbf"
        )
    ):
        found = {"internships"}
    if (
        previous in LIB
        and found.issubset({"campuses", "main_campus"})
        and has("güney merkez çarşı sağlık gece hafta haftasonu pazar cumartesi saat kaçta açık weekend weekends hours")
    ):
        found.add("library_hours")
    if "internships" in found and "exchange_programs" in found:
        found.remove("internships")
    if found == {"student_email", "obs"} and has("mail eposta"):
        found = {"student_email"}
    if found == {"student_email", "password_reset"}:
        return ["student_email"], corrected
    if "campuses" in found and len(found) > 1:
        found.remove("campuses")
    if (
        found <= {"credits", "graduation_requirements", "graduation_credits"}
        and found
        and (
            "graduation_credits" in found
            or (
                "credits" in found
                and (
                    "graduation_requirements" in found
                    or has("mezun mezuniyette toplam total graduation")
                    or previous == "graduation_requirements"
                    and not has("donemlik semester")
                )
            )
        )
    ):
        return ["graduation_credits"], corrected
    if not found and previous in STAGE and has("sure suresi suruyor days long duration"):
        return ["duration"], corrected
    if not found and previous in STAGE and has("iletisim contact"):
        return ["career"], corrected
    if not found and previous == "credits" and has("donemlik donemde semester"):
        return ["credits"], corrected
    if not found and previous == "attendance" and has("gun days"):
        return ["attendance"], corrected
    if found and found <= STAGE and not has("erasmus"):
        if "duration" in found or has("gun gunu suresi surer suruyor days long duration"):
            return ["duration"], corrected
        if has("sigorta sigortam sigortası sigortayı sigortamı sigortasını insurance") or "insurance" in found:
            return ["insurance"], corrected
        if has("mdbf mühendislik engineering") and has("formu"):
            return ["engineering_form"], corrected
        if "logbook" in found or has("defteri defterini logbook teslim"):
            return ["logbook"], corrected
        if "computer" in found and not has("evrak belgeler formu documents"):
            return ["computer", "engineering_form"], corrected
        if has("mühendislik mdbf engineering") or "engineering_form" in found or previous in ("computer", "engineering_form"):
            return ["engineering_form"], corrected
        if "forms" in found or has("belge evrak belgeler belgeleri evraklar evrakları formu documents forms paperwork"):
            return ["forms"], corrected
        return ["internships"], corrected
    if found & LIB and found <= LIB | {"main_campus", "campuses"}:
        if has("sağlık müzeyyen health"):
            return ["health_library"], corrected
        if has("güney güneyde namık south"):
            return ["south_library"], corrected
        if has("çarşı çarşıda"):
            return ["study"], corrected
        if has("merkez merkezde ibrahim main"):
            return ["main_library"], corrected
        if has("sonu gece haftasonu pazar cumartesi weekend weekends sunday saturday"):
            return ["weekend"], corrected
        return ["library_hours"], corrected
    if "student_affairs" in found and has("telefon telefonu iletişim ulaşabilirim ulaşırım contact phone"):
        return ["contact", "student_affairs"], corrected
    if "common" in found:
        found -= {"exams", "finals"}
    if "finals" in found:
        found.discard("exams")
    if "obs" in found and has("unuttum şifre şifrem şifremi forgot reset"):
        found = {"password_reset"}
    if found == {"registration", "obs"}:
        found = {"registration"}
    if found == {"stix", "obs"}:
        found = {"stix"}
    if found == {"main_campus", "campuses"}:
        found = {"main_campus"}
    if found == {"computer", "finals"}:
        found = {"finals"}
    if found == {"courses", "exams"} and "final" not in s:
        return [], False
    if (
        not found
        and previous in CAT
        and has("nerden alcam gerekli ortalama şartları başvuru saatleri başvurabilirim nerede contact hours apply requirements")
    ):
        return [previous], False
    return sorted(found), corrected


def resolve(msg, previous, lang):
    if blocked(msg, EXTRA):
        return [], False, 0.0, "blocked"
    if lang not in ("tr", "en"):
        tags, changed = parse(msg, previous)
        return tags, changed, 1.0 if tags else 0.0, "alias"
    text = clean(msg)
    words = text.split()
    vocabulary = frozenset(k for k in ALIASES if " " not in k and k.isascii())
    fixed = recover(words, vocabulary, FILL)
    normalized = " ".join(fixed)
    tokens = set(fixed)
    changed = fixed != words or text != norm(msg)
    direct, fuzzy_match = parse(normalized, previous)
    ranked, semantic = INDEX.rank(normalized, previous, msg)
    best, topic = ranked[0]
    gap = best - ranked[1][0]
    course = any(w.startswith(("ders", "course", "class", "lecture")) for w in words)
    failed = any(re.match(r"^(?:kal(?:di|dim|sam|irs|ma|in|sa|dm)|geceme|basarisiz|fail)", w) for w in words)
    if course and failed and not tokens.intersection({"devamsizlik", "attendance", "butunleme", "resit"}):
        return ["failed_course"], changed, 0.94, "intent"
    if "resit" in direct:
        direct = ["exams"] if any(x.startswith(("tarih", "takvim", "date", "schedule")) for x in words) else ["resit"]
    clauses = re.split(r"\s+(?:ve|and|ayrica)\s+", normalized)
    if len(clauses) == 2:
        parts = [parse(part, None)[0] for part in clauses]
        if all(len(part) == 1 for part in parts) and parts[0] != parts[1]:
            return [part[0] for part in parts], changed, 0.90, "compound"
    if direct:
        return (
            direct,
            changed or fuzzy_match,
            0.91 if changed or fuzzy_match else 0.99,
            "context" if previous and direct != parse(normalized, None)[0] else "alias",
        )
    if previous in STAGE and tokens & {"gun", "days", "duration", "sure", "suresi"}:
        return ["duration"], changed, 0.9, "context"
    if previous in STAGE and any(t.startswith(("sigorta", "insurance")) for t in words):
        return ["insurance"], changed, 0.94, "context"
    if previous in STAGE and any(t.startswith(("belge", "evrak", "paperwork", "document")) for t in words):
        return ["forms"], changed, 0.9, "context"
    if previous == "exchange_programs" and tokens & {"sartlari", "basvuru", "ortalama", "requirements", "apply"}:
        return [previous], changed, 0.9, "context"
    if len(words) <= 5 and tokens.intersection({"gun", "days", "sure", "evraklar", "belgeler", "documents", "duration"}):
        return [], changed, 0.3, "clarify"
    if not words:
        return [], changed, 0.0, "none"
    # Rerun the compositional parser without incidental unknown words. Require
    # substantial recognized context, and preserve all competing topic cues.
    known = set(vocabulary) | FILL | {w for a in ALIASES for w in a.split()}
    kept = [w for w in fixed if w in known or NOUN.fullmatch(w) or VERB.fullmatch(w)]
    candidates, _ = parse(" ".join(kept), None) if kept else ([], False)
    if (
        candidates
        and len(kept) >= len(words) * 0.55
        and any(x in vocabulary for x in fixed)
        and len(candidates) <= 2
        and (topic in candidates or best > 0.35 or len(kept) >= len(words) - 1)
    ):
        return candidates, changed, 0.8, "partial"
    if academic(normalized) or (best > 0.39 and gap > 0.08):
        if best > 0.43 and gap > 0.07 or best > 0.31 and gap > 0.04 and semantic[topic] > 0.63:
            return [topic], changed, min(0.89, best), "fusion"
        if semantic:
            order = sorted(semantic, key=semantic.get, reverse=True)
            top = order[0]
            if semantic[top] > 0.59 and semantic[top] - semantic[order[1]] > 0.075:
                return [top], changed, semantic[top], "semantic"
        return [], changed, best, "ambiguous" if best > 0.22 else "missing"
    return [], changed, 0.0, "none"


def answer(c, msg, lang, previous=None, memory=None):
    if memory is None:
        memory = {}
    s = clean(msg)
    tokens = set(s.split())
    loc = policy.LANG[lang]
    tr = lang == "tr"
    analysis = resolve(msg, previous, lang)
    tags, corrected, score, mode = analysis
    if mode == "blocked":
        s = ""
        tokens = set()
    if not tags and mode == "clarify" and previous in CAT:
        tags = [previous]

    def result(reason, text, sources=None, choices=None):
        sources = sources or []
        tag = tags[0] if tags else None
        if reason == "redirect":
            memory.clear()
        if sources:
            memory["sources"] = [x["topic"] for x in sources]
            memory["pending"] = "duration" if tag == "duration" and not memory.get("department") else None
        return dict(
            text=text,
            reason=reason,
            kind={"answer": "followup" if previous and previous == tag else "answer", "greet": "greeting", "clarify": "clarify"}.get(
                reason, "fallback"
            ),
            sources=sources,
            intent=tag,
            intents=tags,
            category={"redirect": "unrelated", "clarify": "clarification", "answer": "verified", "greet": "social"}.get(
                reason, "unverified"
            ),
            engine=INDEX.status,
            method=mode,
            topic_title=tag,
            language=lang,
            confidence="reviewed" if sources else "none",
            confidence_score=round(score, 3) if sources else 0.0,
            corrected=corrected,
            suggestions=choices or [loc["library"], loc["exams"], loc["aid"]],
        )

    if mode == "blocked":
        return result("redirect", loc["redirect"])
    if lang in ("tr", "en"):
        if re.fullmatch(
            r"(?:(?:bu|sen|burasi|burda|burada|hangi|universite|universitesi|universitenin|okul|okulun|kimsin|botusun|"
            r"ne|sorabilirim|sorabiliyorum|yapabilirsin|what|which|university|is|this|who|are|you|can|i|ask|do) ?){1,10}",
            s,
        ) and tokens & {"hangi", "kimsin", "botusun", "sorabilirim", "sorabiliyorum", "yapabilirsin", "who", "which", "what"}:
            tags = []
            return result(
                "greet",
                "Ben Campus, Üsküdar Üniversitesi için geliştirilmiş bağımsız bir asistanım. "
                "Staj, sınav, kayıt ve kampüs hizmetlerini sorabilirsin."
                if tr
                else "I’m Campus, an independent assistant for Üsküdar University. "
                "Ask about internships, exams, registration or campus services.",
            )
        if s in {"naber", "naber kanka", "kanka naber", "nasilsin", "how are you"}:
            tags = []
            return result(
                "greet",
                "İyiyim, sağ ol! Senden naber? Bugün okulda neyi hallediyoruz?"
                if tr
                else "Doing well, thanks! What can I help you with on campus?",
            )
        if s in {"bye", "goodbye", "gorusuruz", "hosca kal", "hoscakal"}:
            tags = []
            return result("greet", "Görüşürüz!" if tr else "See you!")
    if lang in ("tr", "en") and tags:
        if "computer" in tags or "bilgisayar" in tokens or "computer" in tokens:
            memory.update(department="computer", faculty="mdbf")
        for group, options in {
            "degree": ["lisansustu", "on lisans", "lisans"],
            "semester": ["guz", "bahar", "fall", "spring"],
            "faculty": ["mdbf"],
        }.items():
            for item in options:
                if " " + item + " " in " " + s + " ":
                    memory[group] = item
                    break
        years = re.findall(r"\b20[0-9]{2}\b", s)
        if years:
            memory["year"] = " ".join(years[:2])
        if "forms" in tags and memory.get("department") == "computer":
            tags = list(dict.fromkeys("engineering_form" if x == "forms" else x for x in tags))
        if tags[0] == "computer" and memory.get("pending") == "duration":
            tags = ["duration"]
        memory.update(university="uu", previous_topic=previous, topic=tags[0], request=tags[0])

    if mode == "clarify":
        return result(
            "clarify",
            "Hangi süreyi veya işlemi soruyorsun? Örneğin staj süresi mi, devamsızlık hakkı mı?"
            if tr
            else "Which duration or process do you mean, for example internship days or attendance?",
        )
    if mode == "missing":
        return result(
            "missing",
            "Bu konuda doğrulanmış bir kaydım yok. Bölümünü ve hangi işlemi sorduğunu belirtir misin?"
            if tr
            else "I cannot verify that information. Which programme and procedure do you mean?",
        )
    if (
        tags
        and tags[0] in {"failed_course", "resit", "probation", "attendance"}
        and (
            tokens & {"tip", "dis", "dentistry", "medicine", "lisansustu", "graduate", "master", "masters"}
            or memory.get("degree") == "lisansustu"
        )
    ):
        return result(
            "missing",
            "Bu programın özel yönetmeliğini doğrulayamadım. Fakültenin öğrenci işlerine danış."
            if tr
            else "I cannot verify your programme’s specific regulations. Contact your faculty.",
        )
    if lang in ("tr", "en"):
        if tags == ["credits"] and s in {"akts", "ects", "kac akts", "how many ects"}:
            memory["pending"] = "credits"
            return result(
                "clarify",
                "Mezuniyet için toplam AKTS’yi mi, bir dönemde alabileceğin AKTS’yi mi soruyorsun?"
                if tr
                else "Total ECTS for graduation or the semester limit?",
                choices=["Mezuniyet AKTS", "Dönemlik AKTS"] if tr else ["Graduation credits", "Course load"],
            )
        if memory.get("pending") == "credits" and tags == ["graduation_requirements"]:
            tags = ["graduation_credits"]
        if (previous or tags) and tokens & {"ucreti", "ucret", "parali", "fee", "fees", "cost"} and (tags or tokens <= FILL):
            return result(
                "clarify",
                "Bu işlem için doğrulanmış ücret bilgim yok. Öğrenci İşleri ile iletişime geçebilirsin."
                if tr
                else "I cannot confirm the fee. Please contact Student Affairs.",
            )
    if norm(msg) not in {"tesekkurler", "tesekkur ederim", "sagol", "thanks", "thank you"} and norm(msg) in policy.GREET | {
        "merhaba nasilsin",
        "selam nasilsin",
        "selamlar",
        "selam kanka",
        "selam kanka nasilsin",
        "merhabalar",
        "selamlar nasilsin",
        "kanka nasilsin",
        "naber",
        "merhaba kanka",
        "iyi gunler",
        "kolay gelsin",
        "hey how are you",
        "hello how are you",
    }:
        return result("greet", loc["greet"])
    if norm(msg) in {"teşekkürler", "tesekkurler", "tesekkur ederim", "sagol", "thanks", "thank you"} and lang in ("tr", "en"):
        return result(
            "greet",
            "Rica ederim! Başka bir kampüs sorunda da yardımcı olabilirim."
            if tr
            else "You're welcome! I can help with other campus questions too.",
        )
    if not tags:
        if mode == "ambiguous":
            return result(
                "clarify", "Birden fazla konu olabilir. Hangi işlemi yapmak istiyorsun?" if tr else "Which university service do you mean?"
            )
        return result("redirect", loc["redirect"])
    if (
        lang in ("tr", "en")
        and "finals" in tags
        and (
            tokens & {"bahar", "spring", "lisansustu", "tip", "medicine", "dentistry", "dis", "summer", "yaz"}
            or memory.get("semester") in {"bahar", "spring"}
            or memory.get("degree") == "lisansustu"
            or memory.get("year", "") not in {"", "2026", "2027", "2026 2027"}
        )
    ):
        return result(
            "missing",
            "Bu dönem veya düzey için doğrulanmış final programım yok. Fakültenin güncel duyurularını kontrol et."
            if tr
            else "I cannot verify that exam schedule. Check the faculty announcements.",
        )
    if lang in ("tr", "en") and "graduation_credits" in tags and tokens & {"lisansustu", "yuksek", "master", "masters"}:
        return result(
            "clarify",
            "Lisansüstü programın için toplam AKTS’yi doğrulayamadım." if tr else "I cannot verify your graduate programme total.",
        )
    if len(tags) > 2:
        return result("clarify", loc["clarify"])
    sources = []
    for tag in tags:
        code, source = policy.lookup(c, tag, lang, "overview", msg, hosts=HOSTS)
        if not source:
            return result(code, loc[code])
        sources.append(source)
    choices = None
    if tags[0] in ("obs", "password_reset", "student_email", "stix"):
        choices = ["OBS şifremi unuttum", "Öğrenci maili", "STIX"] if tr else ["OBS password", "Student email", "STIX"]
    if tags[0] in STAGE:
        choices = (
            ["Bilgisayar Mühendisliği", "Staj belgeleri", "Staj sigortası", "Staj defteri"]
            if tr
            else ["Computer engineering", "Internship documents", "Internship insurance"]
        )
    if tags[0] in LIB:
        choices = (
            ["Merkez kütüphane", "Güney kütüphane", "Hafta sonu kütüphane"] if tr else ["Main library", "South library", "Weekend library"]
        )
    if tags[0] in ("exams", "finals", "clash"):
        choices = ["MDBF finalleri", "Final çakışması", "Akademik takvim"] if tr else ["Final exams", "Exam clash", "Academic calendar"]
    body = "\n\n".join(r["body"] for r in sources)
    if tags[0] == "duration":
        if memory.get("department") == "computer":
            body += (
                " Bilgisayar Mühendisliği için kesin gün sayısını doğrulayamadım. Bölüm danışmanına sorabilirsin."
                if tr
                else " I cannot verify the exact Computer Engineering duration. Ask your adviser."
            )
        elif memory.get("pending") == "duration":
            body = "Gün sayısını kontrol edebilmem için bölümünü yazabilir misin?" if tr else "Which department should I check?"
            return result("clarify", body, choices=choices)
        else:
            body += " Hangi bölümde okuyorsun?" if tr else " Which department are you in?"
    if tags[0] == "attendance" and tokens & {"gun", "days", "gunluk"}:
        body = (
            "Sabit bir gün sayısı veremem. Dersin toplam süresi ve türü gerekiyor. "
            if tr
            else "The number of days depends on class type and total hours. "
        ) + body
    return result("answer", body, sources, choices)
