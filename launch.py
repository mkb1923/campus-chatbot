"""Local desktop launcher. Bind, start serving, check HTTP, then open a tab."""

import argparse
import http.client
import json
import threading
import time
import webbrowser
from pathlib import Path

from werkzeug.serving import make_server

from src.webapp import create_app

HOST = "127.0.0.1"
PORTS = (5055, 5056, 5057, 5058, 5059)


def bind(app):
    for port in PORTS:
        try:
            return make_server(HOST, port, app, threaded=True)
        except (SystemExit, OSError):
            print(f"{port} kullanilamiyor. Sonraki port deneniyor.", flush=True)
    raise RuntimeError("5055-5059 portlari kullanilamiyor. Diger Campus sunucularini kapatin.")


def serve(app, auto=True):
    with bind(app) as server:
        port = server.server_port
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for _ in range(20):
                conn = http.client.HTTPConnection(HOST, port, timeout=1)
                try:
                    conn.request("GET", "/api/diagnostics")
                    response = conn.getresponse()
                    info = json.loads(response.read(4096))
                    if (
                        response.status == 200
                        and info.get("application") == "Campus V8"
                        and info.get("ready")
                        and info.get("knowledge") == "uskudar-8"
                    ):
                        break
                except (http.client.HTTPException, OSError, ValueError, AttributeError):
                    pass
                finally:
                    conn.close()
                time.sleep(0.15)
            else:
                raise RuntimeError("HTTP hazirlik kontrolu basarisiz.")
            url = f"http://{HOST}:{port}/"
            print("Engine:", info["engine"], "Model:", info["model_issue"] or "OK", flush=True)
            print("Campus V8 hazir | " + url + " | Ctrl+C ile durdurun.", flush=True)
            if auto:
                threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
            while worker.is_alive():
                worker.join(0.4)
        except KeyboardInterrupt:
            pass
        finally:
            server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    serve(create_app(db_path=Path(__file__).resolve().parent / "instance/uskudar.db", uskudar_mode=True), not args.no_browser)
