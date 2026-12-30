#!/usr/bin/env python3
"""Run the portable Pocket Galaxy in a local browser with the bundled routes."""
import hmac
import json
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
MARKER = b"__POCKET_LOCAL_TOKEN__"
MAX_BODY = 65536


def invalid_number(_):
    raise ValueError("Non-finite input")


class GalaxyHandler(BaseHTTPRequestHandler):
    timeout = 10
    server_version = "PocketGalaxy"
    sys_version = ""

    def log_message(self, *_):
        # Keep requests and input data out of terminal logs.
        pass

    def send_bytes(self, status, content, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; "
                         "script-src 'unsafe-inline'; img-src 'self' data: blob:; font-src data:; "
                         "worker-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; "
                         "form-action 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(content)

    def reply(self, status, receipt):
        self.send_bytes(status, json.dumps(receipt, allow_nan=False).encode("utf-8"),
                        "application/json")

    def reject(self, status, message):
        self.reply(status, {"status": "REFUSED", "detail": message, "attempted": False})

    def matches(self, key, value):
        return self.headers.get_all(key, []) == [value]

    def from_local_browser(self):
        return (self.matches("Host", self.server.authority)
                and self.headers.get("Sec-Fetch-Site", "none") in ("none", "same-origin")
                and ("Origin" not in self.headers or self.matches("Origin", self.server.origin)))

    def do_GET(self):
        if not self.from_local_browser():
            return self.reject(403, "Open the address printed by the launcher.")
        if self.path == "/workbench" or self.path.startswith("/workbench?tool="):
            return self.send_bytes(200,self.server.workbench,"text/html")
        if self.path == "/atlas":
            return self.send_bytes(200,(ROOT / "Pocket-Atlas.html").read_bytes(),"text/html")
        if self.path == "/library.json":
            from lab_rea import audits
            return self.send_bytes(200,json.dumps(dict(projects=audits(),public_plans=self.server.connections),
                                                     ensure_ascii=False).encode(),"application/json")
        if self.path == "/recipes.json":
            return self.send_bytes(200,(ROOT/"recipes.json").read_bytes(),"application/json")
        if self.path == "/tools.json":
            return self.send_bytes(200,self.server.index,"application/json")
        if self.path not in ("/", "/Pocket-Galaxy.html"):
            return self.reject(404, "Unknown path.")
        self.send_bytes(200, self.server.page, "text/html")

    def do_POST(self):
        tokens = self.headers.get_all("X-Pocket-Token", [])
        if (not self.from_local_browser() or not self.matches("Origin", self.server.origin)
                or len(tokens) != 1 or not tokens[0].isascii()
                or not hmac.compare_digest(tokens[0], self.server.token)):
            return self.reject(403, "Reopen the galaxy from the launcher.")
        if self.path not in ("/api/local-execute", "/api/local-workflow", "/api/local-task", "/api/local-find"):
            return self.reject(404, "Unknown path.")
        if (self.headers.get_content_type() != "application/json"
                or len(self.headers.get_all("Content-Type", [])) != 1):
            return self.reject(415, "Expected JSON.")
        lengths = self.headers.get_all("Content-Length", [])
        if ("Transfer-Encoding" in self.headers or len(lengths) != 1
                or not lengths[0].isascii() or not lengths[0].isdigit()):
            return self.reject(400, "Expected one body length.")
        if len(lengths[0]) > 6 or int(lengths[0]) > MAX_BODY:
            return self.reject(413, "Request too large.")
        length = int(lengths[0])
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError
            from security_boundary import parse_frame
            message = parse_frame(body)
            if self.path in ("/api/local-task","/api/local-find"):
                from local_discovery import find
                from local_delivery import run_local_task
                if not self.server.slots.acquire(blocking=False):
                    return self.reject(429, "The local runner is busy.")
                try:
                    report=(find(self.server.executor,message,self.server.recipes) if self.path=="/api/local-find"
                            else run_local_task(self.server.executor,message))
                finally:
                    self.server.slots.release()
                return self.reply(200,report)
            if self.path == "/api/local-workflow":
                if isinstance(message,dict) and set(message)=={"route","arguments","mode"}:
                    from local_recipes import bind
                    message={"steps":bind(self.server.executor,message["route"],message["arguments"],self.server.recipes),
                             "mode":message["mode"]}
                if (not isinstance(message, dict) or set(message)!={"steps","mode"}
                        or message["mode"] not in ("plan","execute")
                        or not isinstance(message["steps"], list) or not 1<=len(message["steps"])<=16
                        or any(not isinstance(s,dict) or not isinstance(s.get("route"),str)
                               or s["route"] not in self.server.local for s in message["steps"])):
                    return self.reject(400, "Use 1 to 16 local steps.")
                from workflow import run_workflow
                if not self.server.slots.acquire(blocking=False):
                    return self.reject(429, "The local runner is busy.")
                try:
                    report=run_workflow(self.server.executor,message["steps"],message["mode"])
                finally:
                    self.server.slots.release()
                return self.reply(200,report)
            if (not isinstance(message, dict) or set(message) != {"route", "arguments"}
                    or not isinstance(message["route"], str)
                    or not isinstance(message["arguments"], dict)):
                raise ValueError
        except (ValueError, RecursionError, TimeoutError):
            return self.reject(400, "Supply a route name and an arguments object.")
        route = message["route"]
        if route not in self.server.executor.routes:
            return self.reply(404, {"status": "UNBOUND", "attempted": False,
                                    "detail": "No built-in route with this name."})
        if not self.server.slots.acquire(blocking=False):
            return self.reject(429, "The local runner is busy.")
        try:
            receipt = self.server.executor.run(route, message["arguments"], mode="execute")
        finally:
            self.server.slots.release()
        code = {"EXECUTED": 200, "REFUSED": 400, "PROVIDER_FAILED": 502}.get(receipt["status"], 500)
        self.reply(code, receipt)


def make_server():
    if sys.version_info < (3, 10):
        raise SystemExit("Pocket Galaxy requires Python 3.10 or later.")
    html = ROOT / "Pocket-Galaxy.html"
    bridge = SOURCE / "execution-bridge"
    if not html.is_file() or not (bridge / "pocket_executor.py").is_file():
        raise SystemExit("Extract the entire ZIP before starting Pocket Galaxy.")
    page = html.read_bytes()
    if MARKER not in page:
        raise SystemExit("This HTML file is missing the local launcher connection.")
    sys.path.insert(0, str(bridge))
    from pocket_executor import Executor
    from offline_catalog import Catalog
    executor = Executor()
    executor.routes.update(Catalog(SOURCE / "remote-registry.json.gz").routes())
    server = ThreadingHTTPServer(("127.0.0.1", 0), GalaxyHandler)
    server.authority = "127.0.0.1:" + str(server.server_port)
    server.origin = "http://" + server.authority
    server.token = secrets.token_urlsafe(32)
    server.page = page.replace(MARKER, server.token.encode("ascii"))
    server.workbench=(ROOT/"Workbench.html").read_bytes().replace(MARKER,server.token.encode("ascii"))
    server.local={n for n,r in executor.routes.items() if r.kind=="local_compute"}
    entries=json.loads((ROOT/"ROUTE-INVENTORY.json").read_bytes())["routes"]
    server.index=json.dumps([{k:r[k] for k in ("route","description","example_arguments","input_schema","runtime","standalone") if k in r}
                             for r in entries if r["route"] in server.local],separators=(",",":")).encode()
    server.connections=[{"route":row["route"],"description":row["description"]} for row in entries if row["kind"]=="public_read"]
    server.recipes=json.loads((ROOT/"recipes.json").read_bytes())
    server.executor = executor
    server.slots = threading.BoundedSemaphore(3)
    return server


def main():
    sys.dont_write_bytecode = True
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true", help="Start only the loopback launcher; open the printed address yourself.")
    options = parser.parse_args()
    with make_server() as server:
        url = server.origin + "/"
        print("Pocket to Infinity is running at", url, flush=True)
        print("Keep this window open. Press Ctrl+C to stop.", flush=True)
        if not options.no_browser:
            threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
