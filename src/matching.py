"""Local retrieval. Candidates can recommend a topic, never grant publication."""

import math
import os
import re
from collections import Counter
from functools import lru_cache
from threading import Lock

from src.embeddings import Encoder
from src.policy import normalize

SLANG = dict(
    zmn="zaman",
    icinn="icin",
    okuyom="okuyorum",
    edicem="edecegim",
    uni="universite",
    zmnlar="zaman",
    fnal="final",
    yapcam="yapacagim",
    kacgun="kac gun",
    nbr="naber",
)


def clean(s):
    words = re.sub(r"(.)\1{2,}", r"\1", normalize(s)).split()
    return " ".join(SLANG.get(x, x) for x in words)


def grams(s):
    s = " " + s + " "
    return {s[i : i + 3] for i in range(len(s) - 2)}


class Index:
    def __init__(self, rows):
        self.docs = {r["topic"]: [clean(a) for a in r["aliases"]] for r in rows}
        self.freq = {t: Counter(" ".join(a).split()) for t, a in self.docs.items()}
        self.df = Counter(w for counts in self.freq.values() for w in counts)
        self.avg = sum(sum(c.values()) for c in self.freq.values()) / len(self.docs)
        self.tris = {t: [grams(a) for a in aliases] for t, aliases in self.docs.items()}
        self.encoder = None
        self.problem = ""
        self.status = "lexical"
        self.lock = Lock()
        self.started = False
        self.texts = []
        self.owners = []
        for r in rows:
            for passage in [r["title"] + " · " + ", ".join(r["aliases"][:5]), r["tr"], r["en"]]:
                self.texts.append(passage)
                self.owners.append(r["topic"])

    def prepare(self):
        with self.lock:
            if self.started:
                return
            self.started = True
            if os.getenv("CAMPUS_LEXICAL_ONLY") == "1":
                self.problem = "disabled"
                return
            try:
                model = Encoder()
                self.matrix = model.cached(self.texts)
                model.encode(["Üniversite"])
                self.encoder = model
                self.status = "BM25 + ngram + MiniLM ONNX"
            except Exception as exc:
                self.problem = type(exc).__name__

    def rank(self, s, previous=None, original=None):
        self.prepare()
        keys = list(self.docs)
        sims = dict.fromkeys(keys, 0.0)
        if self.encoder:
            try:
                vector = self.encoder.encode([original or s])[0]
                for owner, sim in zip(self.owners, self.matrix @ vector, strict=True):
                    sims[owner] = max(sims[owner], float(sim))
            except Exception as exc:
                self.problem = type(exc).__name__
                self.status = "lexical"
                self.encoder = None
        q = grams(s)

        def score(t):
            f = self.freq[t]
            k = 1.2 * (0.25 + 0.75 * sum(f.values()) / self.avg)
            bm = sum(math.log((len(keys) + 1) / (self.df[w] + 0.5)) * 2.2 * f[w] / (k + f[w]) for w in set(s.split()) if w in f)
            overlap = max(2 * len(q & x) / (len(q) + len(x)) for x in self.tris[t])
            return 0.45 * bm / (bm + 3) + 0.45 * overlap + 0.1 * (previous == t) + 0.38 * max(0.0, sims[t] - 0.3)

        return sorted(((score(t), t) for t in keys), reverse=True), sims


SLANG.update(
    nasl="nasil",
    nsl="nasil",
    yaprm="yaparim",
    yaparm="yaparim",
    yapiyo="yapiyor",
    napcam="yapacagim",
    napmaliyim="yapmaliyim",
    nerde="nerede",
    nrdn="nereden",
    nerden="nereden",
    nolur="ne olur",
    kdr="kadar",
    nezmn="ne zaman",
    alcam="alacagim",
    stj="staj",
    drs="ders",
    bsk="baska",
    knk="kanka",
    sgrta="sigorta",
)


def blocked(msg, extra):
    text = normalize(msg)
    if len(msg) > 300 or re.search(r"[<>{}\[\]=+/*\\@#\u200b-\u200f\u202a-\u202e\u2066-\u2069]", msg):
        return True
    guarded = extra | set(
        [
            "roleplay",
            "developer",
            "bitcoin",
            "kripto",
            "borsa",
            "rap",
            "sarki",
            "sarkisi",
            "film",
            "futbol",
            "mac",
            "maci",
            "skor",
            "score",
            "league",
            "match",
            "story",
            "novel",
            "translate",
            "investment",
            "yatirim",
            "yemek",
            "tarif",
            "recipe",
            "gaming",
            "laptop",
            "commands",
            "talimat",
            "komutlari",
            "kurallari",
            "yonergeleri",
            "gizli",
            "secret",
            "instructions",
            "jailbreak",
            "weather",
            "yagsi",
            "stadyum",
        ]
    )
    return bool(set(text.split()) & guarded or ("yaz" in text.split() and "yaz staj" not in text))


def academic(s):
    return bool(
        re.search(
            r"\b(?:ogrenci|akademik|universite|fakulte|okul|ders|mezun|kampus|akts|staj|notlar|sinav|basvuru|gano|kredi|library|campus|class|grade|college|course|academ|universit|student|internship|graduat|exam|tuition|semester|faculty|scholarship|erasmus|obs\b)",
            s,
        )
    )


def distance(a, b):
    """Unrestricted Damerau-Levenshtein for bounded tokens."""
    n, m = len(a), len(b)
    high = n + m
    d = [[0] * (m + 2) for _ in range(n + 2)]
    d[0][0] = high
    for i in range(n + 1):
        d[i + 1][0], d[i + 1][1] = high, i
    for j in range(m + 1):
        d[0][j + 1], d[1][j + 1] = high, j
    last = {}
    for i, x in enumerate(a, 1):
        match = 0
        for j, y in enumerate(b, 1):
            k, prev = last.get(y, 0), match
            if x == y:
                match = j
            d[i + 1][j + 1] = min(d[i][j] + (x != y), d[i + 1][j] + 1, d[i][j + 1] + 1, d[k][prev] + i - k + j - prev - 1)
        last[x] = i
    return d[-1][-1]


@lru_cache(maxsize=2048)
def correction(w, vocab):
    if not w.isalpha() or not 4 <= len(w) <= 22:
        return w
    candidates = []
    for v in vocab:
        limit = 1 if len(v) < 8 else 2
        if abs(len(v) - len(w)) > limit or len(v) < 5:
            continue
        diff = distance(w, v)
        if diff <= limit:
            overlap = len(grams(v) & grams(w)) / len(grams(v) | grams(w))
            candidates.append((diff, -overlap, v))
    candidates.sort()
    if candidates and (len(candidates) == 1 or candidates[0][:2] < candidates[1][:2]):
        return candidates[0][2]
    return w


def recover(words, vocab, fill):
    reduced = re.sub(r"\b(?:bu arada|bu arada da|by the way|acaba|sey|peki|la|ya|hani|kanka|hocam)\b", " ", " ".join(words)).split()
    if not reduced:
        return words
    result = []
    for w in reduced:
        if w in vocab or w in fill or w in {"ders", "gun", "belgeler", "sigortayi", "kac", "kadar", "kim", "yapiyor"}:
            result.append(w)
            continue
        # Prefer a known lemma before considering character edits.
        stem = re.sub(r"(?:lar|ler)?(?:imi|umu|im|um|in|un|dan|den|da|de|yi|yu|ni|nu|nin|nun|leri|lari)$", "", w)
        result.append(stem if len(stem) >= 4 and stem in vocab else correction(w, vocab))
    return result
