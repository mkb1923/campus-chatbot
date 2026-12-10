"""Light structured text for chatbot answers (safe: it is parsed into blocks, never treated as HTML).

An answer is plain text. These line prefixes add structure; the CLI shows them as readable plain text and the web
page builds DOM nodes from the blocks (text only, links limited to the pages of this site).

    ## Heading                  a heading
    - item                      a bullet
    1. item                     a numbered step
    !! text                     an important notice
    ?? Label | value            an information row (hours, office, ...)
    [[Label|/faq]]              a link to a page of this site (only paths in LINK_PATHS)
Everything else is a paragraph.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

LINK_PATHS = ("/announcements", "/calendar", "/events", "/faq", "/support", "/map")
_LINK = re.compile(r"\[\[([^\]|\n]{1,60})\|(/[a-z]{1,20})\]\]")
_STEP = re.compile(r"^(\d{1,2})[.)] +(.+)$")


def parse(text: str) -> List[Dict[str, Any]]:
    """Blocks: {"type": heading|bullet|step|notice|info|links|text, ...}."""
    blocks: List[Dict[str, Any]] = []
    for raw in text.split("\n"):
        line = raw.rstrip()
        if not line.strip():
            continue
        links = [{"label": m.group(1), "path": m.group(2)} for m in _LINK.finditer(line) if m.group(2) in LINK_PATHS]
        rest = _LINK.sub("", line).strip()
        if line.startswith("## "):
            blocks.append({"type": "heading", "text": line[3:].strip()})
        elif line.startswith("- "):
            blocks.append({"type": "bullet", "text": line[2:].strip()})
        elif line.startswith("!! "):
            blocks.append({"type": "notice", "text": line[3:].strip()})
        elif line.startswith("?? ") and "|" in line:
            label, value = line[3:].split("|", 1)
            blocks.append({"type": "info", "label": label.strip(), "text": value.strip()})
        elif _STEP.match(line):
            m = _STEP.match(line)
            blocks.append({"type": "step", "n": int(m.group(1)), "text": m.group(2).strip()})
        elif links and not rest:
            pass
        else:
            blocks.append({"type": "text", "text": rest if links else line.strip()})
        if links:
            blocks.append({"type": "links", "links": links})
    return blocks


def to_plain(text: str) -> str:
    """Readable plain text for the terminal and the text log."""
    if not any(m in text for m in ("## ", "- ", "!! ", "?? ", "[[")) and not _STEP.search(text):
        return text
    out: List[str] = []
    for b in parse(text):
        kind = b["type"]
        if kind == "heading":
            out.append(b["text"] if not out else "\n" + b["text"])
        elif kind == "bullet":
            out.append("  • " + b["text"])
        elif kind == "step":
            out.append("  %d. %s" % (b["n"], b["text"]))
        elif kind == "notice":
            out.append("  ! " + b["text"])
        elif kind == "info":
            out.append("  %s: %s" % (b["label"], b["text"]))
        elif kind == "links":
            out.append("  → " + ", ".join("%s (%s)" % (x["label"], x["path"]) for x in b["links"]))
        else:
            out.append(b["text"])
    return "\n".join(out)
