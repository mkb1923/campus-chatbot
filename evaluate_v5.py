"""Small, fixed, synthetic release check. Run on Linux from the repository root."""

import csv
import json
import os
import platform
import resource
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from demo import HOST, seed
from src import evidence, policy
from src.webapp import create_app


def measure(fn):
    t = time.perf_counter()
    result = fn()
    return result, round((time.perf_counter() - t) * 1000, 3)


def quantiles(values):
    return dict(p50_ms=statistics.median(values), p95_ms=sorted(values)[int(0.95 * len(values)) - 1])


def run(path):
    os.environ.update(CAMPUS_SOURCE_HOSTS=HOST, CAMPUS_ADVISER="")
    os.environ.pop("CAMPUS_BOT_STORE_UNANSWERED", None)

    def make():
        return create_app(db_path=path, rate_limit=5000)

    app, cold = measure(make)
    _, warm = measure(make)
    errors = []
    correct = good = retrieved = expected = ood = blocked = unsupported = 0
    with app.app_context():
        c = app.config["GET_DB"]()
        _, load = measure(lambda: seed(c))
        with open("tests/holdout_v5.tsv", encoding="utf8") as f:
            rows = list(csv.reader(f, delimiter="\t"))
        for lang, target, facet, message in rows:
            reply = policy.answer(c, message, lang)
            hit = (reply["intent"] or "-") == target
            correct += hit
            if target == "-":
                ood += 1
                blocked += reply["reason"] == "redirect"
            expected += facet != "-"
            retrieved += bool(reply["sources"])
            valid = False
            for source in reply["sources"]:
                url = f"https://{HOST}/{lang}/{target}/{facet}"
                valid = source["url"] == url and source["locator"] == "§ 1"
                good += valid
                unsupported += not bool(
                    c.execute("""SELECT 1 FROM passages WHERE doc=? AND body=? AND approved=1""", (source["id"], reply["text"])).fetchone()
                )
            if not hit or valid != (facet != "-") or (facet == "-" and reply["sources"]):
                errors.append(message)
        raw = [measure(lambda: policy.lookup(c, "library_hours", "en", "hours", "library opening times"))[1] for _ in range(500)]
        _, parse = measure(lambda: evidence.extract("sample.txt", b"Library hours 9 to 5\n" * 100))

    def request(i):
        client = app.test_client()
        lang, _, _, message = rows[i % len(rows)]
        response, elapsed = measure(lambda: client.post("/api/chat", json=dict(message=message, language=lang, private=True)))
        if response.status_code != 200:
            raise RuntimeError(response.status_code)
        return elapsed

    request(0)
    with ThreadPoolExecutor(max_workers=8) as pool:
        concurrent = list(pool.map(request, range(256)))
    return dict(
        system=platform.platform(),
        python=platform.python_version(),
        cpu=next(
            (line.split(":")[-1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),
            "unknown",
        ),
        app_init_ms=[cold, warm],
        seed_14_ms=load,
        parse_100_lines_ms=parse,
        cases=len(rows),
        intent_correct=correct,
        expected_sources=expected,
        returned_sources=retrieved,
        correct_citations=good,
        unsupported_extracts=unsupported,
        redirected=blocked,
        out_of_scope=ood,
        misses=errors,
        lookup=quantiles(raw),
        api_8_threads=quantiles(concurrent),
        peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        print(json.dumps(run(Path(folder) / "eval.db"), indent=2, ensure_ascii=False))
