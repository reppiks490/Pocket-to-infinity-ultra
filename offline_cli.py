"""Bridge for the small, self-contained ULTRA component set. No downloads."""
import base64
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


def unique_object(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("Duplicate key")
    return out


def read_json(data):
    if data == "-":
        data = sys.stdin.buffer.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise Refusal("INPUT_LIMIT", "JSON exceeds 12 MB.")
    try:
        value = json.loads(data, object_pairs_hook=unique_object)
        if not isinstance(value, dict):
            raise ValueError("Object required")
        json.dumps(value, allow_nan=False)
        return value
    except (ValueError, OverflowError, RecursionError):
        raise Refusal("INPUT_INVALID", "Use a JSON object with unique keys and finite numbers.") from None


def manifest():
    try:
        path = CORE / "manifest.json"
        if CORE.is_symlink() or path.is_symlink() or not path.is_file():
            raise ValueError()
        with path.open("rb") as src:
            raw = src.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError()
        data = json.loads(raw, object_pairs_hook=unique_object)
        if not isinstance(data, dict) or set(data) != {"digest", "files", "tools", "inventory_digest"}:
            raise ValueError()
        files = data["files"]
        if hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != data["digest"]:
            raise ValueError()
        if not {"host.mjs", "runtime.mjs", "engine.mjs"} <= files.keys():
            raise ValueError()
        remaining = LIMIT
        for name, digest in files.items():
            p = CORE / name
            if not re.fullmatch(r"(?:forge/(?:packs/)?)?[a-z-]+\.mjs", name) or p.resolve() != p or not p.is_file():
                raise ValueError()
            # Bound aggregate source verification, not just the manifest itself.
            source_hash = hashlib.sha256()
            with p.open("rb") as src:
                while True:
                    block = src.read(min(65536, remaining + 1))
                    if not block:
                        break
                    remaining -= len(block)
                    if remaining < 0:
                        raise ValueError()
                    source_hash.update(block)
            if source_hash.hexdigest() != digest:
                raise ValueError()
        tools = data["tools"]
        if not isinstance(tools, list) or not tools:
            raise ValueError()
        for t in tools:
            if (not isinstance(t, dict) or set(t) != {"id", "title", "pack"}
                    or not isinstance(t["id"], str) or not re.fullmatch(r"ultra\.[a-z0-9_.-]+", t["id"])
                    or not isinstance(t["title"], str) or not t["title"].strip()
                    or not isinstance(t["pack"], str) or f"forge/packs/{t['pack']}.mjs" not in files):
                raise ValueError()
        ids = [t["id"] for t in tools]
        if len(ids) != len(set(ids)):
            raise ValueError()
        inventory_digest = hashlib.sha256(json.dumps(tools, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        if inventory_digest != data["inventory_digest"]:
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
    manifest_info = manifest()
    node = node_runtime()
    if not node:
        raise Refusal("RUNTIME_UNAVAILABLE", "Offline calculations need a trusted Node.js 22+ executable on PATH.", 4)
    cmd = [node, "--disable-proto=throw", "--max-old-space-size=256", str(CORE / "host.mjs")]
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "TZ": "UTC"}
    if name == "mcp":
        os.execve(node, cmd + ["mcp"], env)
    request = json.dumps({"name": name, "args": args}, ensure_ascii=False, allow_nan=False).encode()
    if len(request) > LIMIT:
        raise Refusal("INPUT_LIMIT", "Request exceeds 12 MB.")
    try:
        result = subprocess.run(cmd, cwd=CORE, env=env, input=request, capture_output=True, timeout=190)
    except subprocess.TimeoutExpired:
        raise Refusal("DEADLINE_EXCEEDED", "Local runtime stopped.", 124) from None
    except OSError:
        raise Refusal("RUNTIME_UNAVAILABLE", "Check Node.js 22+ and the offline source manifest.", 4) from None
    try:
        output = json.loads(result.stdout, object_pairs_hook=unique_object)
        if not isinstance(output, dict):
            raise ValueError()
        status = output.get("status")
        failed = status in ("STOPPED", "FAILED", "REFUSED", "PARTIAL")
        if result.returncode not in (0, 3) or failed != (result.returncode == 3):
            raise ValueError()
        if name == "offline.call" and not failed:
            mode = args.get("mode")
            execute = mode == "execute"
            if (mode not in ("plan", "execute") or output.get("mode") != mode
                    or output.get("route") != args.get("id") or output.get("offline") is not True
                    or output.get("status") != ("EXECUTED" if execute else "SHAPE_CHECKED")
                    or type(output.get("attempt_count")) is not int
                    or output["attempt_count"] != int(execute)
                    or type(output.get("retry_count")) is not int or output["retry_count"] != 0):
                raise ValueError()
            digests = ("input_sha256", "bundle_sha256", "result_sha256") if execute else ("input_sha256", "bundle_sha256")
            if any(not isinstance(output.get(k), str) or not re.fullmatch(r"[0-9a-f]{64}", output[k]) for k in digests):
                raise ValueError()
            descriptor = next((t for t in manifest_info["tools"] if t["id"] == args.get("id")), None)
            if descriptor is None or output.get("pack") != descriptor["pack"] or output.get("permission") != "local_compute":
                raise ValueError()
            bundle = hashlib.sha256(json.dumps({"digest": manifest_info["digest"], "pack": descriptor["pack"]},
                                                sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            if output["bundle_sha256"] != bundle:
                raise ValueError()
            execution_fields = {"result", "result_sha256", "validated_output", "file_sha256", "bytes"}
            if not execute and execution_fields.intersection(output):
                raise ValueError()
            if execute:
                if output.get("validated_output") is not True or "result" not in output:
                    raise ValueError()
                value = output["result"]
                file = value.get("file") if isinstance(value, dict) else None
                if file is not None:
                    if not isinstance(file, dict) or not isinstance(file.get("base64"), str):
                        raise ValueError()
                    encoded_file = file["base64"]
                    if len(encoded_file) > 15_000_000:
                        raise ValueError()
                    raw = base64.b64decode(encoded_file, validate=True)
                    if (base64.b64encode(raw).decode("ascii") != encoded_file
                            or type(output.get("bytes")) is not int or output["bytes"] != len(raw)
                            or output.get("file_sha256") != hashlib.sha256(raw).hexdigest()):
                        raise ValueError()
                elif "file_sha256" in output or "bytes" in output:
                    raise ValueError()
        encoded = json.dumps(output, ensure_ascii=True, allow_nan=False)
    except (ValueError, TypeError, AttributeError, KeyError, OverflowError, RecursionError):
        raise Refusal("INVALID_RESPONSE", "Offline runtime response did not match the request and process status.", 4) from None
    print(encoded)
    return result.returncode


def configure(sub):
    sub.add_parser("doctor", help="Read-only runtime and inventory check")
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
