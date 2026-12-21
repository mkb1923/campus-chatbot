"""Optional next-question ordering. The provider never writes a reply or selects evidence."""

import http.client
import json
import os
import threading
import time
from collections import deque
from urllib.parse import urlsplit

_recent = deque()
_lock = threading.Lock()


def order(topic, options):
    provider = os.getenv("CAMPUS_ADVISER", "")
    if provider not in ("openai", "ollama") or len(options) < 2:
        return options
    with _lock:
        now = time.monotonic()
        while _recent and now - _recent[0] > 60:
            _recent.popleft()
        if len(_recent) >= 12:
            return options
        _recent.append(now)
    connection = None
    try:
        endpoint = urlsplit(os.environ["CAMPUS_ADVISER_URL"])
        model = os.environ["CAMPUS_ADVISER_MODEL"]
        if not endpoint.hostname or endpoint.username or endpoint.query or endpoint.fragment:
            return options
        if endpoint.scheme == "https":
            connection = http.client.HTTPSConnection(endpoint.hostname, endpoint.port, timeout=1.5)
        elif endpoint.scheme == "http" and endpoint.hostname in ("localhost", "127.0.0.1", "::1"):
            connection = http.client.HTTPConnection(endpoint.hostname, endpoint.port, timeout=1.5)
        else:
            return options
        headers = {"Content-Type": "application/json"}
        if os.getenv("CAMPUS_ADVISER_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["CAMPUS_ADVISER_KEY"]
        prompt = f"Choose one likely next campus question for {topic}. Reply with only one key from {','.join(options)}."
        body = dict(model=model, messages=[dict(role="user", content=prompt)], stream=False)
        if provider == "openai":
            body.update(max_tokens=16)
        else:
            body.update(options={"num_predict": 16})
        connection.request("POST", endpoint.path or "/", json.dumps(body), headers)
        response = connection.getresponse()
        if response.status != 200:
            return options
        payload = json.loads(response.read(8192))
        msg = payload["message"] if provider == "ollama" else payload["choices"][0]["message"]
        key = msg["content"]
        if isinstance(key, str) and key.strip() in options:
            return [key.strip()] + [k for k in options if k != key.strip()]
    except (OSError, http.client.HTTPException, ValueError, KeyError, IndexError, TypeError, RecursionError):
        pass
    finally:
        if connection:
            connection.close()
    return options
