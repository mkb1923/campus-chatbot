"""Small helpers shared by the public web app and the admin panel."""

from __future__ import annotations

import re
import time
from collections import defaultdict, deque
from typing import Any, Deque, Dict, Optional, Tuple

from flask import Response, jsonify

MAX_MESSAGE_CHARS = 300
RATE_LIMIT = 30           # chat requests ...
RATE_WINDOW = 60.0        # ... per this many seconds, per client address
MAX_TRACKED_CLIENTS = 5000

_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")


def clean_message(value: Any) -> Tuple[Optional[str], Optional[str]]:
    """Validate a user message. Returns (message, error_code)."""
    if not isinstance(value, str):
        return None, "invalid_message"
    message = _CONTROL.sub(" ", value).strip()
    if not message:
        return None, "empty_message"
    if len(message) > MAX_MESSAGE_CHARS:
        return None, "message_too_long"
    return message, None


class RateLimiter:
    """Sliding-window limiter kept in memory (one process)."""

    def __init__(self, limit: int = RATE_LIMIT, window: float = RATE_WINDOW) -> None:
        self.limit, self.window = limit, window
        self.hits: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, client: str, now: Optional[float] = None) -> float:
        """Return 0 if allowed, otherwise the seconds to wait."""
        now = time.monotonic() if now is None else now
        if len(self.hits) > MAX_TRACKED_CLIENTS:
            self.hits = defaultdict(deque, {k: v for k, v in self.hits.items()
                                            if v and now - v[-1] < self.window})
        queue = self.hits[client]
        while queue and now - queue[0] >= self.window:
            queue.popleft()
        if len(queue) >= self.limit:
            return max(1.0, self.window - (now - queue[0]))
        queue.append(now)
        return 0.0


def api_error(code: str, message: str, status: int) -> Tuple[Response, int]:
    return jsonify({"error": code, "message": message}), status
