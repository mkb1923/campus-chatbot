"""Run the chatbot against the benchmark questions and measure real accuracy.

``data/benchmark.json`` holds hand-labelled questions. Every number comes from running the engine, nothing is cached or
estimated. A question can have an expected intent tag, ``"fallback"`` (out of domain), ``"clarify"`` (the bot must ask which
topic is meant) or a list of tags (a multi-question message). ``prev`` lists earlier messages of the same conversation.
"""

from __future__ import annotations

import json
import random
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .bot import Chatbot
from .knowledge import KnowledgeBase

DEFAULT_BENCHMARK = Path(__file__).resolve().parent.parent / "data" / "benchmark.json"
CATEGORIES = ("correct", "typo", "suffix", "ambiguous", "multi", "ood", "smalltalk", "negation", "context")


def load_cases(path: Union[str, Path] = DEFAULT_BENCHMARK) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    cases = data["cases"] if isinstance(data, dict) else data
    for case in cases:
        if not isinstance(case.get("text"), str) or "expect" not in case or case.get("category") not in CATEGORIES:
            raise ValueError("bad benchmark case: %r" % (case,))
    return cases


def judge(reply: Any, expect: Union[str, List[str]], accept: Any = ()) -> bool:
    """Is the reply what the benchmark expects? ``accept`` lists other intent tags that are also a correct answer."""
    if isinstance(expect, list):
        return reply.kind == "multi" and set(expect) <= set(reply.intents)
    if expect == "fallback":
        return reply.kind == "fallback"
    if expect == "clarify":
        return reply.kind == "clarify"
    return (reply.intent == expect or reply.intent in accept) and reply.kind in ("answer", "followup", "multi")


def run(kb: KnowledgeBase, cases: Optional[List[Dict[str, Any]]] = None, tags: Optional[set] = None) -> Dict[str, Any]:
    """Run the cases and return the report. ``tags`` limits the run to cases whose expected tags all exist in ``tags``."""
    cases = load_cases() if cases is None else cases
    known = tags if tags is not None else {i.tag for i in kb.intents}

    def runnable(case: Dict[str, Any]) -> bool:
        exp = case["expect"]
        names = exp if isinstance(exp, list) else [exp]
        return all(n in ("fallback", "clarify") or n in known for n in names)

    started = time.perf_counter()
    rows: List[Dict[str, Any]] = []
    for case in cases:
        if not runnable(case):
            continue
        bot = Chatbot(kb, rng=random.Random(1))
        for earlier in case.get("prev", []):
            bot.respond(earlier)
        reply = bot.respond(case["text"])
        rows.append({"text": case["text"], "expect": case["expect"], "category": case["category"], "lang": case["lang"],
                     "ok": judge(reply, case["expect"], case.get("accept", ())), "got_kind": reply.kind, "got_intent": reply.intent,
                     "got_intents": list(reply.intents), "confidence": reply.confidence,
                     "score": round(reply.confidence_score, 2)})
    elapsed = time.perf_counter() - started

    def group(key: Any) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, List[int]] = defaultdict(lambda: [0, 0])
        for row in rows:
            for name in key(row):
                out[name][0] += 1 if row["ok"] else 0
                out[name][1] += 1
        return {name: {"correct": c, "total": t, "accuracy": c / t if t else 0.0} for name, (c, t) in sorted(out.items())}

    def expected_tags(row: Dict[str, Any]) -> List[str]:
        exp = row["expect"]
        return exp if isinstance(exp, list) else [exp] if exp not in ("fallback", "clarify") else []

    conf = group(lambda r: [r["confidence"]])
    wrong_high = [r for r in rows if not r["ok"] and r["confidence"] == "high" and r["expect"] != "clarify"]
    correct = sum(1 for r in rows if r["ok"])
    return {
        "total": len(rows), "correct": correct, "accuracy": correct / len(rows) if rows else 0.0,
        "by_category": group(lambda r: [r["category"]]), "by_language": group(lambda r: [r["lang"]]),
        "by_intent": group(expected_tags), "by_confidence": conf, "wrong_high_confidence": len(wrong_high),
        "failures": [r for r in rows if not r["ok"]], "seconds": round(elapsed, 3),
        "ran_at": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
    }


def format_report(report: Dict[str, Any]) -> str:
    lines = ["Benchmark: %d/%d correct (%.1f%%), %d wrong answers with high confidence, %.2fs"
             % (report["correct"], report["total"], report["accuracy"] * 100, report["wrong_high_confidence"], report["seconds"])]
    for title, key in (("category", "by_category"), ("language", "by_language"), ("confidence", "by_confidence")):
        lines.append("By %s:" % title)
        for name, v in report[key].items():
            lines.append("  %-10s %3d/%-3d %5.1f%%" % (name, v["correct"], v["total"], v["accuracy"] * 100))
    return "\n".join(lines)
