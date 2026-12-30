"""Offline, line-delimited MCP for Pocket's evidence-checked tasks.

One computation runs at a time. No client-supplied filesystem paths, arbitrary
tools, network, or active content. Stdio identifiers cannot be reused in a
session. Cancellation skips queued calls or discards a running call's output.
"""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import re
import sys
from threading import Event, Lock

from .local import ROUTES, describe, dispatch
from .local.contracts import Refused, canonical, fields, inspect_input, load_json


SAMPLES = Path(__file__).resolve().parents[1] / "samples"
MAX_FRAME = 65536
MAX_RESULT = 2 * 1024 * 1024
MAX_PENDING = 8
MAX_REQUESTS = 4096
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")


def object_schema(properties, required=()):
    return {"type": "object", "properties": properties, "required": list(required),
            "additionalProperties": False}


AUTH = {"type": "boolean", "default": False, "description": "Only true permits local computation."}
TASK_INPUTS = {
    "goal": {"type": "string", "minLength": 1, "maxLength": 512},
    "inputs": {"type": "object", "description": "Inline data only. See pocket_solve_routes examples."},
    "execute_authorized": AUTH,
    "permissions": object_schema({
        "allow_local_compute": {"type": "boolean"},
        "allow_public_reads": {"type": "boolean", "enum": [False]},
        "approved_routes": {"type": "array", "items": {"type": "string"}},
    }),
    "reviewed_workflow_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$",
                                 "description": "Pin the workflow_sha256 from a previous plan."},
    "return_bundle": {"type": "boolean", "default": False,
                      "description": "Include the report ZIP as base64. Requires authorization."},
}
TOOLS = [
    {"name": "pocket_solve",
     "description": (
         'Plan an offline task, e.g. {"goal":"Report totals by team","inputs":{"csv":'
         '"team,hours\\nA,2\\nB,3","group":"team","value":"hours"}}. Supply documents plus query '
         'for a cited brief, files + changed + tests for static impact, values for projections, '
         'left + right for reconciliation, schema + records for a Python validator. For US CPI, '
         'US state population, CODATA and Mauna Loa CO2, use a dated question with inputs {}. '
         'Set execute_authorized true to compute. Review partial '
         'results before use. Use pocket_solve_routes for examples. No external actions.'),
     "inputSchema": object_schema(TASK_INPUTS, ("goal", "inputs"))},
    {"name": "pocket_solve_routes",
     "description": ("Discover reviewed local routes and task example names. Use an exact route ID "
                     "in query for an example input, or pass example to load a complete task request."),
     "inputSchema": object_schema({"query": {"type": "string", "maxLength": 120},
                                   "example": {"type": "string", "maxLength": 120}})},
    {"name": "pocket_solve_execute",
     "description": "Check one route with inline args. Set execute_authorized true for a result and hashes.",
     "inputSchema": object_schema({"route": {"type": "string"}, "args": {"type": "object"},
                                   "execute_authorized": AUTH}, ("route", "args"))},
]
for tool in TOOLS:
    tool["annotations"] = {"readOnlyHint": True, "destructiveHint": False,
                           "idempotentHint": True, "openWorldHint": False}


def samples(kind):
    # Neither paths nor module names come from the caller.
    path = SAMPLES / {"tasks": "tasks.json", "routes": "routes.json"}[kind]
    if path.resolve() != path or not path.is_file() or path.stat().st_size > 512000:
        raise Refused("Reinstall the reviewed example files.")
    data = load_json(path.read_bytes())
    if type(data) is not dict:
        raise Refused("Malformed example inventory.")
    inspect_input(data)
    return data


def examples(name=None):
    tasks = samples("tasks")
    if name is None:
        return {"examples": {k: v["goal"] for k, v in tasks.items()}}
    if type(name) is not str or name not in tasks:
        raise Refused("Unknown task example. List examples first.")
    return tasks[name]


def routes(query=""):
    if type(query) is not str or len(query) > 120:
        raise Refused("Supply a short text query.")
    inspect_input(query)
    query = query.strip().casefold()
    terms = re.findall(r"\w+", query)
    found = []
    for name in sorted(ROUTES):
        d = describe(name)
        text = (name + " " + d["description"]).casefold()
        if query in ROUTES and name != query:
            continue
        if query and (not terms or not all(term in text for term in terms)):
            continue
        if name == query:
            d["example"] = samples("routes").get(name)
        found.append(d)
    return {"count": len(found), "routes": found, "attempted": False}


def solve(request, *, files):
    from .tasks import run_task
    return run_task(request, run=request.get("execute_authorized") is True, files=files)


def bundle(files, result):
    from .bundle import pack, verify
    blob = pack(files, result)
    if verify(blob).get("status") != "VERIFIED":
        raise Refused("Report bundle failed verification.")
    return blob


def call(name, args):
    """Run a single allowlisted MCP request. Only an actual boolean enables execution."""
    fields(args, [], args if type(args) is dict else [])
    inspect_input(args)
    if name == "pocket_solve_routes":
        fields(args, [], ["query", "example"])
        if "example" in args:
            if "query" in args or type(args["example"]) is not str:
                raise Refused("Supply one example name or a route query.")
            return {"request": examples(args["example"]), "attempted": False}
        return {**routes(args.get("query", "")), **examples()}
    enabled = args.get("execute_authorized", False)
    if type(enabled) is not bool:
        raise Refused("Execution authorization must be a boolean.")
    if name == "pocket_solve_execute":
        fields(args, ["route", "args"], ["execute_authorized"])
        if type(args["route"]) is not str or type(args["args"]) is not dict:
            raise Refused("Supply route ID and an args object.")
        return dispatch(args["route"], args["args"], run=enabled)
    if name != "pocket_solve":
        raise Refused("Unknown task tool.")
    fields(args, ["goal", "inputs"], TASK_INPUTS)
    request = dict(args)
    inline = request.pop("return_bundle", False)
    if type(inline) is not bool or (inline and not enabled):
        raise Refused("Return a bundle only for authorized local computation.")
    files = {}
    result = solve(request, files=files)
    if inline and files and result["status"] in ("TASK_EXECUTED", "TASK_PARTIAL"):
        blob = bundle(files, result)
        result = dict(result, bundle={"mime": "application/zip", "bytes": len(blob),
                                      "sha256": sha256(blob).hexdigest(),
                                      "base64": base64.b64encode(blob).decode("ascii")})
    return result


def parse(raw):
    if len(raw) > MAX_FRAME:
        raise Refused("Input exceeds 64 KiB.")
    message = load_json(raw.decode("utf8"))
    canonical(message)  # Reject NaN, infinite JSON numbers, and lone surrogate escapes.
    return message


def error(rid, code, message):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def reply(rid, result):
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def content(rid, value):
    raw = canonical(value)
    if len(raw) > MAX_RESULT:
        value = {"status": "FAILED", "reason": "Response too large. Use a smaller input or CLI bundle."}
        raw = canonical(value)
    result = {"structuredContent": value, "content": [{"type": "text", "text": raw.decode("utf8")}],
              "isError": value.get("status") in ("REFUSED", "FAILED", "TASK_BLOCKED", "CANCELLED")}
    return reply(rid, result)


def valid_id(rid):
    return ((type(rid) is int and abs(rid) < 2**53) or
            (type(rid) is str and len(rid) <= 128 and rid.isprintable()))


class Session:
    """Each session owns one queue, one worker, and bounded replay protection."""

    def __init__(self, worker):
        self.worker = worker
        self.phase = "new"
        self.seen = set()
        self.pending = {}
        self.lock = Lock()

    @staticmethod
    def write(message):
        sys.stdout.buffer.write(canonical(message) + b"\n")
        sys.stdout.buffer.flush()

    def compute(self, rid, params, cancelled):
        try:
            value = {} if cancelled.is_set() else call(params["name"], params.get("arguments", {}))
            message = content(rid, value)
        except Refused as exc:
            message = content(rid, {"status": "REFUSED", "reason": str(exc)})
        except Exception:
            # Never copy caller values, tracebacks, environment, or local paths to the wire.
            message = content(rid, {"status": "FAILED", "reason": "Local task could not be completed."})
        with self.lock:
            del self.pending[rid]
            if cancelled.is_set():
                message = content(rid, {"status": "CANCELLED", "reason": "Result discarded."})
            self.write(message)

    def accept(self, frame):
        if type(frame) is not dict or frame.get("jsonrpc") != "2.0" or type(frame.get("method")) is not str:
            return error(None, -32600, "Invalid request.")
        method = frame["method"]
        params = frame.get("params", {})
        if "id" not in frame:
            if type(params) is dict:
                if method == "notifications/initialized" and self.phase == "initializing":
                    self.phase = "ready"
                if method == "notifications/cancelled":
                    cid = params.get("requestId")
                    if valid_id(cid) and cid in self.pending:
                        self.pending[cid].set()
            return None  # A notification is never an instruction to run a tool.
        rid = frame["id"]
        if not valid_id(rid):
            return error(None, -32600, "Invalid ID.")
        if rid in self.seen:
            return error(rid, -32600, "Duplicate ID. No second attempt was made.")
        if len(self.seen) >= MAX_REQUESTS:
            return error(rid, -32000, "Request budget exhausted. Start a new session.")
        self.seen.add(rid)
        if type(params) is not dict:
            return error(rid, -32602, "Invalid params.")
        if method == "ping":
            return reply(rid, {})
        if method == "initialize":
            if self.phase != "new":
                return error(rid, -32600, "Already initialized.")
            version = params.get("protocolVersion")
            if type(version) is not str:
                return error(rid, -32602, "Supply protocolVersion.")
            self.phase = "initializing"
            return reply(rid, {"protocolVersion": version if version in VERSIONS else VERSIONS[0],
                               "serverInfo": {"name": "pocket-solve", "version": "1.0.0"},
                               "capabilities": {"tools": {"listChanged": False}}})
        if self.phase != "ready":
            return error(rid, -32002, "Initialize and send notifications/initialized first.")
        if method == "tools/list":
            return reply(rid, {"tools": TOOLS})
        if method != "tools/call":
            return error(rid, -32601, "Unknown method.")
        if (params.get("name") not in [t["name"] for t in TOOLS] or
                type(params.get("arguments", {})) is not dict or
                params.keys() - {"name", "arguments", "_meta"}):
            return error(rid, -32602, "Use a listed tool and named arguments.")
        if len(self.pending) >= MAX_PENDING:
            return error(rid, -32000, "Queue full. No execution attempted.")
        cancel = self.pending[rid] = Event()
        self.worker.submit(self.compute, rid, params, cancel)
        return None


def serve():
    with ThreadPoolExecutor(max_workers=1) as worker:
        session = Session(worker)
        stream = sys.stdin.buffer
        while raw := stream.readline(MAX_FRAME + 1):
            if len(raw) > MAX_FRAME:
                while raw and not raw.endswith(b"\n"):
                    raw = stream.readline(MAX_FRAME + 1)
                raw = b""
            with session.lock:
                try:
                    message = session.accept(parse(raw))
                except (ValueError, OverflowError, RecursionError):
                    message = error(None, -32700, "Invalid or oversized JSON.")
                if message is not None:
                    session.write(message)
    return 0
