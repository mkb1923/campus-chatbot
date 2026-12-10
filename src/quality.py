"""Chatbot quality dashboard data: knowledge-base health checks and stored benchmark runs.

Everything shown on the dashboard comes from a real execution: ``run_benchmarks`` runs the development
and the held-out benchmark against the live knowledge base and stores the compact result in the
``meta`` table (key ``last_benchmark``), so the page can show it later.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

from src import benchmark
from src.db import get_meta, set_meta, utc_now
from src.knowledge import KnowledgeBase

HELDOUT = Path(__file__).resolve().parent.parent / "data" / "benchmark_heldout.json"
MAX_FAILURES = 40


def kb_health(kb: KnowledgeBase) -> Dict[str, Any]:
    """Counts and weak spots of the knowledge base (no benchmark needed)."""
    weak: List[Dict[str, Any]] = []
    for intent in kb.intents:
        notes = []
        for lang in ("tr", "en"):
            if len(intent.examples.get(lang, [])) < 2:
                notes.append("fewer than 2 %s examples" % lang)
            if not intent.responses.get(lang):
                notes.append("no %s answer" % lang)
        if len(intent.patterns) < 2:
            notes.append("fewer than 2 patterns")
        if len(intent.keywords) < 3:
            notes.append("fewer than 3 keywords")
        if notes:
            weak.append({"tag": intent.tag, "notes": notes})
    return {
        "intents": len(kb.intents), "categories": len(kb.categories), "synonym_groups": len(kb.synonyms),
        "patterns": sum(len(i.patterns) for i in kb.intents), "keywords": sum(len(i.keywords) for i in kb.intents),
        "examples": sum(len(v) for i in kb.intents for v in i.examples.values()),
        "with_followups": sum(1 for i in kb.intents if i.followups), "weak": weak,
    }


def _compact(report: Dict[str, Any]) -> Dict[str, Any]:
    keep = ("total", "correct", "accuracy", "by_category", "by_language", "by_intent", "by_confidence", "wrong_high_confidence")
    out = {k: report[k] for k in keep}
    out["failures"] = [{k: f.get(k) for k in ("text", "expect", "category", "lang", "got_kind", "got_intent", "confidence")}
                       for f in report["failures"][:MAX_FAILURES]]
    out["failure_count"] = len(report["failures"])
    out["seconds"] = round(report.get("seconds", 0.0), 2)
    return out


def run_benchmarks(conn: sqlite3.Connection, kb: KnowledgeBase, kb_version: int, who: str) -> Dict[str, Any]:
    result: Dict[str, Any] = {"ran_at": utc_now(), "kb_version": kb_version, "by": who, "intents": len(kb.intents),
                              "dev": _compact(benchmark.run(kb)), "heldout": None}
    if HELDOUT.exists():
        result["heldout"] = _compact(benchmark.run(kb, benchmark.load_cases(HELDOUT)))
    set_meta(conn, "last_benchmark", json.dumps(result, ensure_ascii=False))
    return result


def last_benchmark(conn: sqlite3.Connection) -> Dict[str, Any]:
    try:
        value = json.loads(get_meta(conn, "last_benchmark", "null"))
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def runtime_stats(conn: sqlite3.Connection, since: str) -> Dict[str, Any]:
    """Real conversation outcomes from the anonymous events table (no message text)."""
    rows = conn.execute("SELECT kind, confidence, COUNT(*) AS n FROM chat_events WHERE day >= ? GROUP BY kind, confidence",
                        (since,)).fetchall()
    total = sum(r["n"] for r in rows)
    fallback = sum(r["n"] for r in rows if r["kind"] == "fallback")
    clarify = sum(r["n"] for r in rows if r["kind"] == "clarify")
    conf: Dict[str, int] = {}
    for r in rows:
        conf[r["confidence"] or "none"] = conf.get(r["confidence"] or "none", 0) + r["n"]
    return {"total": total, "fallback": fallback, "clarify": clarify, "confidence": conf}
