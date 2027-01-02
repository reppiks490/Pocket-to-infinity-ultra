"""Bridge for the small, self-contained ULTRA component set. No downloads."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CORE = ROOT / "offline"
LIMIT = 12_000_000


class Refusal(Exception):
    def __init__(self, code, detail, status=3):
        super().__init__(detail)
        self.code, self.status = code, status


def read_json(data, *, parse_float=None, parse_int=None):
    if data == "-":
        data = sys.stdin.buffer.read(LIMIT + 1)
    if type(data) not in (str, bytes):
        raise Refusal("INPUT_INVALID", "Use a UTF-8 JSON object.")
    try:
        size = len(data.encode("utf-8")) if isinstance(data, str) else len(data)
        if size > LIMIT:
            raise Refusal("INPUT_LIMIT", "JSON exceeds 12 MB.")
        # The JS host accepts UTF-8 only; do not implicitly transcode UTF-16/32.
        if isinstance(data, bytes):
            data = data.decode("utf-8-sig")
    except UnicodeError:
        raise Refusal("INPUT_INVALID", "Use a UTF-8 JSON object.") from None
    def unique(pairs):
        out = dict(pairs)
        if len(out) != len(pairs):
            raise ValueError("Duplicate key")
        return out
    try:
        value = json.loads(data, object_pairs_hook=unique, parse_float=parse_float, parse_int=parse_int)
        if not isinstance(value, dict):
            raise ValueError("Object required")
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return value
    except (ValueError, OverflowError, RecursionError):
        raise Refusal("INPUT_INVALID", "Use a JSON object with unique keys and finite numbers.") from None


def manifest():
    try:
        if CORE.is_symlink() or (CORE / "manifest.json").is_symlink():
            raise ValueError()
        data = json.loads((CORE / "manifest.json").read_bytes())
        files = data["files"]
        if hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != data["digest"]:
            raise ValueError()
        if not {"host.mjs", "runtime.mjs", "engine.mjs"} <= files.keys():
            raise ValueError()
        for name, digest in files.items():
            p = CORE / name
            if not re.fullmatch(r"(?:forge/(?:packs/)?)?[a-z-]+\.mjs", name) or p.resolve() != p or not p.is_file():
                raise ValueError()
            if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                raise ValueError()
        ids = [t["id"] for t in data["tools"]]
        if len(ids) != len(set(ids)) or not all(k.startswith("ultra.") for k in ids):
            raise ValueError()
        return data
    except (OSError, RuntimeError, KeyError, ValueError, TypeError, AttributeError):
        raise Refusal("COMPONENT_INVALID", "Offline source inventory is missing or has changed. Restore the reviewed checkout.", 4) from None


def node_runtime():
    binary = shutil.which("node")
    if not binary:
        return None
    binary = Path(binary).resolve()
    if binary.is_relative_to(ROOT) or binary.parent == Path.cwd().resolve():
        return None
    return str(binary)


def local(name, args=None):
    manifest()
    node = node_runtime()
    if not node:
        raise Refusal("RUNTIME_UNAVAILABLE", "Offline calculations need a trusted Node.js 22+ executable on PATH.", 4)
    cmd = [node, "--disable-proto=throw", "--max-old-space-size=256", str(CORE / "host.mjs")]
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "TZ": "UTC"}
    if name == "mcp":
        os.execve(node, cmd + ["mcp"], env)
    try:
        request = json.dumps({"name": name, "args": args}, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, OverflowError, RecursionError):
        raise Refusal("INPUT_INVALID", "Use finite JSON with valid UTF-8 scalar text.") from None
    if len(request) > LIMIT:
        raise Refusal("INPUT_LIMIT", "Request exceeds 12 MB.")
    try:
        result = subprocess.run(cmd, cwd=CORE, env=env, input=request, capture_output=True, timeout=190)
    except subprocess.TimeoutExpired:
        raise Refusal("DEADLINE_EXCEEDED", "Local runtime stopped.", 124) from None
    except (ValueError, OSError):
        raise Refusal("RUNTIME_UNAVAILABLE", "Check Node.js 22+ and the offline source manifest.", 4) from None
    def unique_response(pairs):
        out = dict(pairs)
        if len(out) != len(pairs):
            raise ValueError("Duplicate response key")
        return out
    try:
        output = json.loads(result.stdout.decode("utf-8"), object_pairs_hook=unique_response)
        if not isinstance(output, dict):
            raise ValueError()
        # Mirror the reviewed host's failure-status set. Descriptors and
        # discovery may legitimately omit a status; no success is invented.
        failed = output.get("status") in ("REFUSED", "PARTIAL", "FAILED", "STOPPED")
        if result.returncode != (3 if failed else 0):
            raise ValueError()
        encoded = json.dumps(output, ensure_ascii=True, allow_nan=False)
    except (ValueError, TypeError, OverflowError, RecursionError, AttributeError):
        raise Refusal("RUNTIME_RESPONSE_INVALID", "Local runtime returned an inconsistent or invalid response.", 4) from None
    print(encoded)
    return result.returncode


def configure(sub):
    doctor = sub.add_parser("doctor", help="Read-only runtime and inventory check")
    doctor.add_argument("--summary", action="store_true", help="Human-readable inventory summary (default JSON)")
    sub.add_parser("mcp", help="Serve only the first-party offline tools over stdio")
    sub.add_parser("describe").add_argument("id")
    finder = sub.add_parser("suggest")
    finder.add_argument("query")
    finder.add_argument("--limit", type=int, default=5)
    finder.add_argument("--max-bytes", type=int)
    for op in ("workflow", "verify-workflow", "batch"):
        parser = sub.add_parser(op)
        parser.add_argument("request", help="JSON object or - for stdin")
        if op == "workflow":
            parser.add_argument("--run", action="store_true", help="Without this flag only preflight the workflow")


def command(a):
    if a.cmd == "mcp":
        return local("mcp")
    if a.cmd == "suggest":
        args = {"query": a.query, "limit": a.limit}
        if a.max_bytes is not None:
            args["maxBytes"] = a.max_bytes
        return local("offline.find", args)
    if a.cmd == "describe":
        return local("offline.describe", {"id": a.id})
    if a.cmd == "workflow":
        return local("offline.workflow", {"mode": "execute" if a.run else "plan", "workflow": read_json(a.request)})
    return local("offline." + a.cmd.replace("-", "_"), read_json(a.request))
