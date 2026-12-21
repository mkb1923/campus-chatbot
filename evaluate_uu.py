"""Review topic and routing on the public API. No network or user DB."""

import json
import statistics
from pathlib import Path
from time import perf_counter

from src.uskudar import CAT
from src.webapp import create_app


def evaluate():
    root = Path(__file__).parent / "tests"
    app = create_app(uskudar_mode=True, rate_limit=5000)
    client = app.test_client()
    misses = []
    elapsed = []
    counts = {}

    def ask(lang, msg, state=""):
        before = perf_counter()
        res = client.post("/api/chat", json=dict(message=msg, language=lang, state=state, private=True))
        elapsed.append(1000 * (perf_counter() - before))
        if res.status_code != 200:
            raise RuntimeError(res.status_code)
        return res.json

    def check(group, lang, msg, tag, prior=""):
        state = ask(lang, prior)["state"] if prior else ""
        r = ask(lang, msg, state)["reply"]
        good = (
            (r["reason"] == "redirect" and not r["sources"])
            if tag == "redirect"
            else (
                r["intent"] == tag
                and bool(r["sources"])
                and r["sources"][0]["url"] == CAT[tag]["url"]
                and r["text"] == "\n\n".join(CAT[s["topic"]][lang] for s in r["sources"])
            )
        )
        pair = counts.setdefault(group, [0, 0])
        pair[0] += int(good)
        pair[1] += 1
        if not good:
            misses.append([tag, msg, r["intent"]])

    for line in (root / "uu_cases.txt").read_text(encoding="utf8").splitlines():
        tag, *items = line.split("|")
        assert len(items) == 10
        for i, msg in enumerate(items):
            lang = "tr" if i < (8 if tag in ("forms", "internships") else 7) else "en"
            check(lang, lang, msg, tag)
    for line in (root / "uu_scope.txt").read_text(encoding="utf8").splitlines():
        lang, *items = line.split("|")
        for msg in items:
            check("redirect", lang, msg, "redirect")
    for line in (root / "uu_followup.txt").read_text(encoding="utf8").splitlines():
        lang, prior, msg, tag = line.split("|")
        check("context", lang, msg, tag, prior)
    for line in (root / "uu_unseen.tsv").read_text(encoding="utf8").splitlines():
        lang, tag, msg = line.split("|")
        check("new_questions", lang, msg, tag)
    return dict(
        counts=counts,
        requests=len(elapsed),
        p50_ms=round(statistics.median(elapsed), 3),
        p95_ms=round(sorted(elapsed)[int(len(elapsed) * 0.95) - 1], 3),
        misses=misses,
    )


if __name__ == "__main__":
    print(json.dumps(evaluate(), ensure_ascii=False, indent=2))
