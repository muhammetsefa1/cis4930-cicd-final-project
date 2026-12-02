"""Two-service deployment demo using only Python's standard library."""
import json
import os
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROLE = os.environ.get("APP_ROLE", "frontend")
VERSION = os.environ.get("APP_VERSION", "local")
BACKEND = os.environ.get("BACKEND_URL", "http://backend:8000")
DATA = Path(os.environ.get("DATA_FILE", "/data/counter.json"))
LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, content_type="application/json"):
        payload = json.dumps(body).encode() if isinstance(body, dict) else body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def proxy(self, path, method="GET"):
        try:
            req = urllib.request.Request(BACKEND + path, method=method)
            with urllib.request.urlopen(req, timeout=3) as response:
                self.send(response.status, json.load(response))
        except (OSError, urllib.error.URLError, ValueError):
            self.send(503, {"error": "Backend is not available"})

    def do_GET(self):
        if self.path == "/health":
            self.send(200, {"status": "ok", "role": ROLE, "version": VERSION})
        elif ROLE == "backend" and self.path == "/counter":
            with LOCK:
                value = json.loads(DATA.read_text())["count"] if DATA.exists() else 0
            self.send(200, {"count": value, "storage": "docker-volume", "version": VERSION})
        elif ROLE == "frontend" and self.path == "/api/health":
            self.proxy("/health")
        elif ROLE == "frontend" and self.path == "/api/counter":
            self.proxy("/counter")
        elif ROLE == "frontend" and self.path == "/":
            self.send(200, Path("index.html").read_text(), "text/html; charset=utf-8")
        else:
            self.send(404, {"error": "Not found"})

    def do_POST(self):
        if ROLE == "frontend" and self.path == "/api/counter":
            self.proxy("/counter", "POST")
        elif ROLE == "backend" and self.path == "/counter":
            with LOCK:
                value = json.loads(DATA.read_text())["count"] if DATA.exists() else 0
                DATA.parent.mkdir(parents=True, exist_ok=True)
                temporary = DATA.with_suffix(".tmp")
                temporary.write_text(json.dumps({"count": value + 1}))
                temporary.replace(DATA)
            self.send(200, {"count": value + 1, "storage": "docker-volume", "version": VERSION})
        else:
            self.send(404, {"error": "Not found"})


if __name__ == "__main__":
    print(f"Starting {ROLE} version {VERSION}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Handler).serve_forever()
