"""Run in a fresh process for each engine. Optional argument points to a V7 export."""

import json
import sys
import tempfile
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter


def evaluate():
    tests = Path(__file__).resolve().parent / "tests"
    if len(sys.argv) > 1:
        sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    from src.uskudar import CAT, INDEX
    from src.webapp import create_app

    with tempfile.TemporaryDirectory() as d:
        client = create_app(db_path=Path(d) / "uskudar.db", uskudar_mode=True, rate_limit=500).test_client()
        rows = []

        def ask(lang, target, group, msg, state=""):
            start = perf_counter()
            data = client.post("/api/chat", json=dict(message=msg, language=lang, private=True, state=state)).get_json()
            ms = round(1000 * (perf_counter() - start), 2)
            reply = data["reply"]
            sources = reply["sources"]
            expected = target.split(",")
            got = reply.get("intents") or [reply["intent"]]
            matched = got == expected if len(expected) > 1 else reply["intent"] == target
            bad = sum(
                s["topic"] not in CAT or CAT[s["topic"]]["url"] != s["url"] or CAT[s["topic"]][lang] not in reply["text"] for s in sources
            )
            covered = matched and not bad and all(any(s["topic"] == t for s in sources) for t in expected)
            rows.append(
                dict(
                    q=msg,
                    group=group,
                    expected=expected,
                    got=got,
                    intent=matched,
                    reason=reply["reason"],
                    method=reply.get("method"),
                    score=reply["confidence_score"],
                    links=len(sources),
                    bad=bad,
                    ok=reply["reason"] == "redirect" if group == "ood" else covered,
                    ms=ms,
                )
            )
            return data["state"]

        for line in (tests / "v8_holdout.txt").read_text(encoding="utf8").splitlines():
            ask(*line.split("|"))
        for block in (tests / "v8_dialogues.txt").read_text(encoding="utf8").strip().split("\n\n"):
            state = ""
            for line in block.splitlines():
                lang, target, msg = line.split("|")
                state = ask(lang, target, "dialogue", msg, state)
        domain = [r for r in rows if r["group"] in ("typo", "normal")]
        ms = [r["ms"] for r in rows if r["group"] != "dialogue"]
        summary = dict(
            engine=INDEX.status,
            domain=len(domain),
            intent=sum(r["intent"] for r in domain),
            covered=sum(r["ok"] for r in domain),
            rejected=sum(r["reason"] == "redirect" for r in domain),
            typo=sum(r["ok"] and r["group"] == "typo" for r in domain),
            ood_answer=sum(r["group"] == "ood" and bool(r["links"]) for r in rows),
            ood_redirect=sum(r["group"] == "ood" and r["ok"] for r in rows),
            dialogue=sum(r["group"] == "dialogue" and r["ok"] for r in rows),
            links=sum(r["links"] for r in rows),
            bad=sum(r["bad"] for r in rows),
            p50=median(ms),
            p95=round(quantiles(ms, n=20, method="inclusive")[18], 2),
        )
        print(json.dumps(dict(summary=summary, rows=rows), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    evaluate()
