"""Controlled load test against a running server (not part of the unit tests).

    CAMPUS_BOT_SECRET=... CAMPUS_BOT_RATE_LIMIT=100000 gunicorn -c gunicorn.conf.py -b 127.0.0.1:8001 wsgi:app
    python tests/load_test.py 127.0.0.1 8001 8 150      # host port threads requests-per-thread

Every thread sends chat questions on one keep-alive connection and, every 10th request, a support ticket (a database
write). The script prints throughput, latency percentiles and the status codes it received.
"""

import http.client
import json
import random
import sys
import threading
import time

QUESTIONS = ["kütüphane kaçta açılıyor", "burs başvurusu nasıl yapılır", "wifi şifresi", "where is the health centre",
             "yemekhane menüsü", "hafta sonu?", "how do I apply for erasmus", "otopark nerede", "bana ödev yapar mısın",
             "sınav tarihleri"]
TICKET = "category=other&subject=load+test+x&message=load+test+message+body&lang=en"


def worker(host, port, count, latencies, codes, lock):
    conn = http.client.HTTPConnection(host, port, timeout=20)
    for k in range(count):
        started = time.perf_counter()
        try:
            conn.request("POST", "/api/chat", json.dumps({"message": random.choice(QUESTIONS)}), {"Content-Type": "application/json"})
            response = conn.getresponse()
            response.read()
            code = response.status
        except OSError as error:
            code = type(error).__name__
        elapsed = (time.perf_counter() - started) * 1000
        with lock:
            latencies.append(elapsed)
            codes[code] = codes.get(code, 0) + 1
        if k % 10 == 0:
            conn.request("POST", "/support", TICKET, {"Content-Type": "application/x-www-form-urlencoded"})
            response = conn.getresponse()
            response.read()
            with lock:
                codes["ticket%d" % response.status] = codes.get("ticket%d" % response.status, 0) + 1


def main(host, port, threads, per_thread):
    latencies, codes, lock = [], {}, threading.Lock()
    pool = [threading.Thread(target=worker, args=(host, port, per_thread, latencies, codes, lock)) for _ in range(threads)]
    started = time.perf_counter()
    for thread in pool:
        thread.start()
    for thread in pool:
        thread.join()
    seconds = time.perf_counter() - started
    latencies.sort()
    n = len(latencies)
    print(json.dumps({"threads": threads, "chat_requests": n, "seconds": round(seconds, 2), "rps": round(n / seconds, 1),
                      "p50_ms": round(latencies[n // 2], 1), "p95_ms": round(latencies[int(n * .95)], 1),
                      "p99_ms": round(latencies[int(n * .99)], 1), "max_ms": round(latencies[-1], 1), "codes": codes}))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
