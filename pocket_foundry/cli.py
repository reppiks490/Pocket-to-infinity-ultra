"""Pocket CLI, same-origin local desktop service and MCP over stdio."""
import json
import re
from pathlib import Path
import sqlite3
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import closing
from threading import BoundedSemaphore
from urllib.parse import urlsplit

from .store import default_db, encode, ensure

WEB = Path(__file__).resolve().parent / "web"
LIMIT = 2_000_000
ACTIONS = ("catalog", "discover", "task", "plan", "run", "get", "history", "note", "search", "save",
           "versions", "export", "import", "export_text", "import_text", "test", "rollback", "compare",
           "audit", "preview", "approve", "deliver", "models", "council", "rate", "recall")


def decode(raw):
    def unique(pairs):
        data = dict(pairs)
        ensure(len(data) == len(pairs), "Duplicate field.")
        ensure(not {"__proto__", "constructor", "prototype"} & data.keys(), "Reserved field.")
        return data
    ensure(len(raw) <= LIMIT, "Request too large.")
    obj = json.loads(raw, object_pairs_hook=unique)
    ensure(type(obj) is dict and len(encode(obj)) <= LIMIT, "Expected a bounded JSON object.")
    return obj


def handle(engine, data):
    try:
        return {"ok": True, "result": engine.dispatch(data)}
    except ValueError as exc:
        return {"ok": False, "error": str(exc)[:450] or "Invalid input."}
    except (KeyError, IndexError, TypeError, AttributeError, ArithmeticError, RecursionError):
        return {"ok": False, "error": "Check required fields, types and size limits."}
    except (RuntimeError, sqlite3.Error, OSError, subprocess.SubprocessError):
        return {"ok": False, "error": "Required local operation or storage unavailable."}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, *args):
        pass

    def reply(self, code, content, mime="application/json; charset=utf-8", preview=False):
        body = content if isinstance(content, bytes) else encode(content).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        policy = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                  "img-src 'self' data: blob:; frame-src 'self' blob:; base-uri 'none'; "
                  "form-action 'none'; frame-ancestors 'none'")
        if preview:
            policy = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                      "sandbox allow-scripts allow-downloads; frame-ancestors 'self'; base-uri 'none'; "
                      "form-action 'none'")
        self.send_header("Content-Security-Policy", policy)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return self.headers.get_all("Host", []) == [f"127.0.0.1:{self.server.server_port}"]

    def do_GET(self):
        urls = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                "/style.css": ("style.css", "text/css")}
        path = urlsplit(self.path).path
        match = re.fullmatch(r"/preview/([a-f0-9]{32})/([A-Za-z][A-Za-z0-9_-]{0,63})", path)
        if self.local() and match:
            from .engine import Engine
            try:
                with closing(Engine(self.server.database, self.server.catalog)) as engine:
                    run = engine.store.get(match[1])
                artifact = next(s for s in run["steps"] if s["id"] == match[2])["output"]["artifact"]
                if artifact["mime"].split(";")[0] == "text/html":
                    return self.reply(200, artifact["text"].encode("utf8"), "text/html; charset=utf-8", True)
            except (KeyError, StopIteration, TypeError, ValueError):
                pass
        if not self.local() or path not in urls:
            return self.reply(404, {"ok": False, "error": "Not found."})
        name, mime = urls[path]
        self.reply(200, (WEB / name).read_bytes(), mime + "; charset=utf-8")

    def do_POST(self):
        origin = f"http://127.0.0.1:{self.server.server_port}"
        if (not self.local() or self.path != "/api" or self.headers.get("Origin", origin) != origin
                or self.headers.get("X-Pocket") != "1" or self.headers.get_content_type() != "application/json"
                or self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1):
            return self.reply(403, {"ok": False, "error": "Use the local Pocket interface."})
        try:
            size = int(self.headers["Content-Length"])
            ensure(0 < size <= LIMIT, "Invalid request size.")
            request = decode(self.rfile.read(size))
        except (ValueError, RecursionError, OverflowError):
            return self.reply(400, {"ok": False, "error": "Expected valid JSON under 2 MB."})
        from .engine import Engine
        with self.server.slots, closing(Engine(self.server.database, self.server.catalog)) as engine:
            result = handle(engine, request)
        self.reply(200 if result["ok"] else 400, result)


def server(path, port):
    from .catalog import Catalog
    catalog = Catalog()
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.database = path
    httpd.catalog = catalog
    httpd.slots = BoundedSemaphore(4)
    return httpd


def configure(sub):
    p = sub.add_parser("foundry", help="Run Pocket workflows, tools, local app and MCP")
    p.add_argument("operation", choices=("serve", "mcp", "request", *ACTIONS))
    p.add_argument("request", nargs="?", help="JSON object or - for stdin")
    p.add_argument("--db", type=Path, default=default_db(), help="Explicit local workspace database")
    p.add_argument("--port", type=int, default=8792)
    p.add_argument("--open", action="store_true", help="Open the local app in the default browser when serving")
    p.set_defaults(handler=command)


def command(a):
    from .engine import Engine
    if a.operation == "serve":
        with server(a.db, a.port) as s:
            print(f"Pocket to Infinity http://127.0.0.1:{s.server_port}/", flush=True)
            if a.open:
                import webbrowser
                webbrowser.open(f"http://127.0.0.1:{s.server_port}/")
            try:
                s.serve_forever()
            except KeyboardInterrupt:
                pass
        return 0
    with closing(Engine(a.db)) as engine:
        if a.operation == "mcp":
            from .mcp import serve
            return serve(engine)
        raw = sys.stdin.buffer.read(LIMIT + 1) if a.request == "-" else (a.request or "{}").encode("utf-8")
        try:
            obj = decode(raw)
            if a.operation != "request":
                obj["action"] = a.operation
            response = handle(engine, obj)
        except (ValueError, OverflowError, RecursionError):
            response = {"ok": False, "error": "Invalid JSON or request size."}
        print(encode(response))
        return 0 if response["ok"] else 3
