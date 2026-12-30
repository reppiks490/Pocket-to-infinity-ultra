#!/usr/bin/env python3
"""MCP stdio bridge: execute approved Pocket route names without per-call setup."""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from adapter import PocketAdapter, PUBLIC_READ_GRANTS
from workflow import load_workflow, preflight_workflow, run_workflow

MAX_FRAME = 65536
WORKFLOWS = {p.stem: p for p in (ROOT / "workflows").glob("*.json")}
RUNTIME = PocketAdapter(authorized_public_routes=PUBLIC_READ_GRANTS)
STATE_DIR = Path(os.environ["POCKET_ATLAS_STATE_DIR"]).expanduser() if os.environ.get("POCKET_ATLAS_STATE_DIR") else None
WORKFLOW_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["id", "title", "steps"],
    "properties": {
        "id": {"type": "string", "pattern": "^[a-z][a-z0-9_-]{0,79}$"},
        "title": {"type": "string", "minLength": 1, "maxLength": 160},
        "steps": {"type": "array", "minItems": 1, "maxItems": 24, "items": {
            "type": "object", "additionalProperties": False, "required": ["id", "route", "args"],
            "properties": {
                "id": {"type": "string", "pattern": "^[a-z][a-z0-9_-]{0,39}$"},
                "route": {"type": "string", "minLength": 3, "maxLength": 81},
                "args": {"type": "object"}
            }
        }}
    }
}
TOOLS = [
    {"name": "atlas_execution_routes", "description": "Find exact route names and their evidence status in the pinned local Pocket runtime.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string", "maxLength": 256}, "intent": {"type": "string", "maxLength": 512}, "routing_options": {"type": "object"}}, "additionalProperties": False}},
    {"name": "atlas_execute", "description": "Execute a bound local Pocket capability by exact route name. Public reads and unknown routes are refused or marked setup required.",
     "inputSchema": {"type": "object", "properties": {"route": {"type": "string", "minLength": 3, "maxLength": 81}, "arguments": {"type": "object"}}, "required": ["route", "arguments"], "additionalProperties": False}},
    {"name": "atlas_validate_workflow", "description": "Preflight a bounded declarative route workflow without invoking any capability.",
     "inputSchema": {"type": "object", "properties": {"workflow": WORKFLOW_SCHEMA}, "required": ["workflow"], "additionalProperties": False}},
    {"name": "atlas_compose_workflow", "description": "Execute a validated declarative workflow by composing exact bound Pocket route names. No shell or arbitrary code is evaluated.",
     "inputSchema": {"type": "object", "properties": {"workflow": WORKFLOW_SCHEMA,
                    "run_id": {"type": "string", "pattern": "^[a-z][a-z0-9_-]{0,79}$"}}, "required": ["workflow"], "additionalProperties": False}},
    {"name": "atlas_run_workflow", "description": "Run one included, verified multi-step workflow by name.",
     "inputSchema": {"type": "object", "properties": {"workflow_id": {"type": "string", "enum": sorted(WORKFLOWS)},
                    "run_id": {"type": "string", "pattern": "^[a-z][a-z0-9_-]{0,79}$"}}, "required": ["workflow_id"], "additionalProperties": False}},
]


def response(request_id, payload=None, error=None):
    out = {"jsonrpc": "2.0", "id": request_id}
    if error is not None:
        out["error"] = error
    else:
        out["result"] = payload
    return out


def handle(request):
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
        return response(request.get("id") if isinstance(request, dict) else None,
                        error={"code": -32600, "message": "Invalid Request"})
    if "id" not in request:
        return None
    ident, method = request["id"], request["method"]
    params = request.get("params") or {}
    if method == "initialize":
        version = params.get("protocolVersion") if isinstance(params, dict) else None
        if version not in ("2025-03-26", "2025-06-18", "2025-11-25"):
            version = "2025-11-25"
        return response(ident, {"protocolVersion": version, "capabilities": {"tools": {"listChanged": False}},
                                "serverInfo": {"name": "pocket-atlas-execution", "version": "0.20.0-atlas1"}})
    if method == "ping":
        return response(ident, {})
    if method == "tools/list":
        return response(ident, {"tools": TOOLS})
    if method != "tools/call" or not isinstance(params, dict):
        return response(ident, error={"code": -32601, "message": "Method not found"})
    name, args = params.get("name"), params.get("arguments", {})
    if not isinstance(args, dict):
        return response(ident, error={"code": -32602, "message": "Arguments must be an object"})
    if name == "atlas_execution_routes" and set(args) <= {"query", "intent", "routing_options"}:
        if "intent" in args:
            if not isinstance(args["intent"], str) or not args["intent"].strip() or len(args["intent"]) > 512:
                return response(ident, error={"code": -32602, "message": "Intent must be a bounded nonempty string"})
            from routing import recommendation
            result = recommendation(RUNTIME.executor, args["intent"], args.get("routing_options"))
        else:
            result = {"count": len(RUNTIME.routes), "routes": RUNTIME.list_routes(args.get("query", ""))}
    elif name == "atlas_execute" and set(args) == {"route", "arguments"} and isinstance(args.get("route"), str) and isinstance(args.get("arguments"), dict):
        result = RUNTIME.invoke_by_name(args["route"], args["arguments"])
    elif name == "atlas_validate_workflow" and set(args) == {"workflow"}:
        try:
            result = {**preflight_workflow(RUNTIME, args["workflow"]), "status": "READY"}
        except (TypeError, ValueError) as exc:
            result = {"workflow_id": args["workflow"].get("id") if isinstance(args["workflow"], dict) else None,
                      "status": "REFUSED", "attempted": False, "detail": str(exc)}
    elif name == "atlas_compose_workflow" and set(args) in ({"workflow"}, {"workflow", "run_id"}):
        result = run_workflow(RUNTIME, args["workflow"], persist_to=STATE_DIR, run_id=args.get("run_id"))
    elif name == "atlas_run_workflow" and set(args) in ({"workflow_id"}, {"workflow_id", "run_id"}) and args["workflow_id"] in WORKFLOWS:
        result = run_workflow(RUNTIME, load_workflow(WORKFLOWS[args["workflow_id"]]),
                              persist_to=STATE_DIR, run_id=args.get("run_id"))
    else:
        return response(ident, error={"code": -32602, "message": "Invalid tool or arguments"})
    is_error = result.get("status") in ("REFUSED", "UNAVAILABLE", "PROVIDER_FAILED", "FAILED", "IN_PROGRESS")
    return response(ident, {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False, allow_nan=False)}],
                             "isError": is_error})


def main():
    while True:
        frame = sys.stdin.buffer.readline(MAX_FRAME + 1)
        if not frame:
            return
        try:
            if len(frame) > MAX_FRAME or not frame.endswith(b"\n"):
                raise ValueError("oversized frame")
            request = json.loads(frame.decode("utf-8", errors="strict"))
            result = handle(request)
            if result is not None:
                sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False, allow_nan=False).encode("utf-8") + b"\n")
                sys.stdout.buffer.flush()
        except Exception:
            sys.stdout.buffer.write(b'{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}\n')
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
