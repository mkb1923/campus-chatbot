"""Frozen evaluation. Do not import these cases into the runtime catalogue."""

import json
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter

from src.uskudar import CAT, INDEX
from src.webapp import create_app


def run():
    client = create_app(uskudar_mode=True, rate_limit=500).test_client()
    for group in ("holdout", "typo"):
        counts = dict(domain=0, intent=0, retrieved=0, redirected=0, ood=0, ood_answer=0, urls=0, bad_url=0)
        ms = []
        errors = []
        for line in (Path(__file__).parent / "tests" / f"v7_{group}.txt").read_text(encoding="utf8").splitlines():
            lang, target, msg = line.split("|")
            start = perf_counter()
            r = client.post("/api/chat", json=dict(message=msg, language=lang, state="", private=True)).json["reply"]
            ms.append(1000 * (perf_counter() - start))
            if target == "redirect":
                counts["ood"] += 1
                counts["ood_answer"] += int(bool(r["sources"]))
                ok = r["reason"] == "redirect"
            else:
                counts["domain"] += 1
                counts["intent"] += int(r["intent"] == target)
                counts["redirected"] += int(r["reason"] == "redirect")
                ok = (
                    bool(r["sources"])
                    and r["intent"] == target
                    and CAT[target][lang] in r["text"]
                    and r["sources"][0]["url"] == CAT[target]["url"]
                )
                counts["retrieved"] += int(ok)
            for item in r["sources"]:
                counts["urls"] += 1
                counts["bad_url"] += int(item["url"] != CAT[item["topic"]]["url"])
            if not ok:
                errors.append([msg, target, r["intent"], r["reason"]])
        print(
            json.dumps(
                dict(
                    group=group,
                    engine=INDEX.status,
                    **counts,
                    p50=round(median(ms), 2),
                    p95=round(quantiles(ms, n=20, method="inclusive")[18], 2),
                    errors=errors,
                ),
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    run()
