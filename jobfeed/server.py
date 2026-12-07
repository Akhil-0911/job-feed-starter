"""Tiny HTTP API over the job feed (standard library only).

    python -m jobfeed.server            # http://127.0.0.1:8000
    GET /jobs?city=Pune&q=analyst       # fresher posts, newest first
    GET /jobs?fresher=false             # include experienced posts too
"""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs

from .feed import load, search

FALSE_VALUES = {"0", "false", "no", "off"}


def make_handler(jobs):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, payload):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parts = urlsplit(self.path)
            if parts.path in ("", "/"):
                return self._send(200, {"endpoint": "/jobs", "params": ["city", "q", "fresher"],
                                        "try": "/jobs?city=Pune&q=analyst"})
            if parts.path.rstrip("/") != "/jobs":
                return self._send(404, {"error": "not found", "try": "/jobs?city=Pune&q=analyst"})
            qs = parse_qs(parts.query)
            first = lambda k: (qs.get(k) or [None])[0]
            fresher = (first("fresher") or "true").strip().lower() not in FALSE_VALUES
            return self._send(200, search(jobs, city=first("city"),
                                          role_contains=first("q"), fresher_only=fresher))

        def log_message(self, fmt, *args):  # keep test output quiet
            if os.environ.get("JOBFEED_LOG"):
                super().log_message(fmt, *args)

    return Handler


def make_server(host="127.0.0.1", port=8000, jobs=None):
    return ThreadingHTTPServer((host, port), make_handler(load() if jobs is None else jobs))


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    srv = make_server(host, port)
    print(f"Serving on http://{host}:{port}/jobs?city=Pune&q=analyst")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
