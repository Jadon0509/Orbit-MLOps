"""Small loopback-only JSON server. Run with python server.py."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import app

ROOT = Path(__file__).parent


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = self.headers.get("Host")
        return host in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"} and self.headers.get("Origin", "http://" + host) == "http://" + host

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, b'{}')
        if self.path == "/health":
            return self.reply(200, b'{"status":"ok"}')
        if self.path not in ("/", "/ui.js"):
            return self.reply(404, b'{}')
        js = self.path == "/ui.js"
        self.reply(200, (ROOT / ("ui.js" if js else "index.html")).read_bytes(),
                   "text/javascript" if js else "text/html")

    def do_POST(self):
        if not self.allowed():
            return self.reply(403, b'{}')
        if self.path != "/api":
            return self.reply(404, b'{}')
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, b'{}')
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 524288:
                raise ValueError("Submit 1 to 524288 bytes.")
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object.")
            result = app.run(data)
            payload = json.dumps(result, allow_nan=False).encode()
        except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
            return self.reply(400, b'{"error":"Invalid input. Check the field values and sample format."}')
        except Exception:
            return self.reply(500, b'{"error":"Local service error. Check files and configuration."}')
        self.reply(200, payload)


if __name__ == "__main__":
    print(f"Open http://127.0.0.1:{app.PORT}", flush=True)
    HTTPServer(("127.0.0.1", app.PORT), Handler).serve_forever()
