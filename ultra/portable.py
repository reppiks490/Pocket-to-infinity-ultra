"""Optional read-only bridge for the earlier verified Pocket W08 portable ZIP."""
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from .common import Refusal, bounded_file, digest, encode, parse, require

W08 = "29773b9d9cbec7ec42325de763709a3693409d14d01c714ee460f609e6d85027"


def exchange(app, calls, node=None):
    """One bounded stdio session. Only trusted installed app or byte-pinned bundle."""
    require(1 <= len(calls) <= 64, "MCP batch limit")
    launch = app / "MCPLaunch.py"
    require(launch.is_file() and not launch.is_symlink() and not app.is_symlink(),
            "verified local runtime required")
    init = dict(protocolVersion="2025-06-18", capabilities={},
                clientInfo=dict(name="pocket-ultra", version="1"))
    messages = [dict(jsonrpc="2.0", id=1, method="initialize", params=init),
                dict(jsonrpc="2.0", method="notifications/initialized")]
    for i, (tool, args) in enumerate(calls, 2):
        messages.append(dict(jsonrpc="2.0", id=i, method="tools/call",
                             params=dict(name=tool, arguments=args)))
    payload = b"".join(encode(m)+b"\n" for m in messages)
    require(len(payload) <= 4_000_000, "MCP input limit")
    with tempfile.TemporaryDirectory(prefix="ultra-home-") as home:
        env = dict(PATH="/usr/local/bin:/usr/bin:/bin", HOME=home, LANG="C.UTF-8", TMPDIR=home)
        if node is not None:
            require(node.is_absolute() and node.is_file() and node.name == "node", "invalid host Node path")
            bindir = Path(home)/"bin"
            bindir.mkdir()
            (bindir/"node").symlink_to(node.resolve())
            env["PATH"] = str(bindir) + ":" + env["PATH"]
        try:
            result = subprocess.run([sys.executable, "-I", "-B", str(launch.resolve())],
                                    cwd=app, env=env, input=payload, timeout=60,
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            raise Refusal("MCP deadline exceeded") from None
    require(result.returncode == 0, "local MCP failed")
    lines = result.stdout.splitlines()
    require(len(lines) == len(calls)+1, "incomplete or duplicate MCP replies")
    values = []
    for index, raw in enumerate(lines, 1):
        r = parse(raw, 8_000_000)
        require(isinstance(r, dict) and r.get("jsonrpc") == "2.0" and type(r.get("id")) is int
                and r["id"] == index and "error" not in r and isinstance(r.get("result"), dict),
                "invalid MCP reply")
        data = r["result"]
        if index == 1:
            require(data.get("protocolVersion") == init["protocolVersion"], "MCP handshake failed")
            continue
        parts = data.get("content")
        require(isinstance(parts, list) and len(parts) == 1 and isinstance(parts[0], dict)
                and parts[0].get("type") == "text" and isinstance(parts[0].get("text"), str),
                "missing MCP content")
        reply = parse(parts[0]["text"], 4_000_000)
        require(isinstance(reply, dict), "invalid MCP result")
        if data.get("isError"):
            require(reply.get("status") in ("REFUSED","UNBOUND","PROVIDER_FAILED"), "tool failed")
        values.append(reply)
    return values


def verify_receipt(out, name, mode, kind=None):
    require(out.get("route") == name and out.get("mode") == mode and
            all(out.get(k) is False for k in ("paid_call_authorized", "trading_authorized",
                                               "production_write_authorized")), "unverified receipt scope")
    if out.get("status") in ("REFUSED", "UNBOUND", "PROVIDER_FAILED"):
        return out
    require(kind is None or kind == out.get("route_kind"), "unexpected permission")
    if mode == "plan":
        require(out.get("status") == "READY_TO_TEST" and out.get("attempted") is False,
                "invalid plan reply")
    else:
        require(out.get("status") == "EXECUTED" and out.get("attempted") is True and "result" in out
                and digest(out["result"]) == out.get("result_sha256"), "invalid execution receipt")
    return out


class Portable:
    def __init__(self, path, node=None):
        self.node = node
        raw = bounded_file(path, 10_000_000)
        require(hashlib.sha256(raw).hexdigest() == W08, "expected the verified W08 portable/Pocket.zip")
        # Authenticate before parsing. Both inspection and execution use exactly these same bytes.
        self.archive = zipfile.ZipFile(io.BytesIO(raw))
        inventory = parse(self.archive.read("ROUTE-INVENTORY.json"), 8_000_000)
        self.routes = {r["route"]: r for r in inventory["routes"]}
        require(len(self.routes) == len(inventory["routes"]) == 1386 and
                sum(r["kind"] == "local_compute" for r in self.routes.values()) == 1093,
                "inventory mismatch")

    def batch(self, requests):
        calls = []
        for name, args, mode in requests:
            entry = self.routes.get(name)
            require(entry and mode in ("plan", "execute"), "invalid portable request")
            require(entry["kind"] == "local_compute" or mode == "plan",
                    "public reads are plan-only in portable mode")
            calls.append(("pocket_execute", dict(route=name, arguments=args, mode=mode)))
        with tempfile.TemporaryDirectory(prefix="ultra-app-") as folder:
            self.archive.extractall(folder)
            replies = exchange(Path(folder), calls, self.node)
        return [verify_receipt(reply, name, mode, self.routes[name]["kind"])
                for (name, _, mode), reply in zip(requests, replies)]
