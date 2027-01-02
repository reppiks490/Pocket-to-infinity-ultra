"""Pocket's local JSON-RPC stdio interface."""
import sys
from .cli import ACTIONS, LIMIT, decode, handle
from .store import encode


def respond(request, engine):
    ident = request.get("id")
    method = request.get("method")
    params = request.get("params", {})
    if "id" not in request:
        return None
    base = {"jsonrpc": "2.0", "id": ident}
    if request.get("jsonrpc") != "2.0" or type(ident) not in (int, str) or type(params) is not dict:
        return dict(base, error={"code": -32600, "message": "Invalid request"})
    if method == "initialize":
        version = params.get("protocolVersion")
        if version not in ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"):
            version = "2025-11-25"
        result = {"protocolVersion": version, "capabilities": {"tools": {}},
                  "serverInfo": {"name": "pocket-to-infinity-foundry", "version": "1.0.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [
            {"name": "pocket_foundry",
             "description": ("Pocket local workflows. Use discover with query, then plan or run with tool and args "
                             "or steps and inputs. Run writes local receipts. Save with id and name. "
                             "Use history, get, versions, test, compare, note and search within this database. "
                             "Pack import replays data locally. Never sends or publishes."),
             "inputSchema": {"type": "object", "required": ["action"],
                             "properties": {"action": {"type": "string", "enum": list(ACTIONS)},
                                            "tool": {"type": "string"}, "args": {"type": "object"},
                                            "query": {"type": "string"}, "id": {"type": "string"},
                                            "steps": {"type": "array", "items": {"type": "object"}},
                                            "inputs": {"type": "object"}, "fresh": {"type": "boolean"},
                                            "pack": {"type": "object"}, "cost": {"type": ["number", "string"]},
                                            "simulate_timeout": {"type": "boolean"},
                                            "cases": {"type": "array", "items": {"type": "object"}},
                                            **{k: {"type": "string"} for k in
                                               ("name", "description", "version", "title", "text", "goal",
                                                "baseline", "candidate", "destination", "audience", "fingerprint",
                                                "model", "verdict")}}}}]}
    elif method == "tools/call":
        if params.get("name") != "pocket_foundry":
            return dict(base, error={"code": -32602, "message": "Unknown tool"})
        reply = handle(engine, params.get("arguments", {}))
        result = {"content": [{"type": "text", "text": encode(reply)}], "isError": not reply["ok"]}
    else:
        return dict(base, error={"code": -32601, "message": "Unknown method"})
    return dict(base, result=result)


def serve(engine):
    while True:
        line = sys.stdin.buffer.readline(LIMIT + 1)
        if not line:
            return 0
        try:
            response = respond(decode(line), engine)
        except (ValueError, OverflowError, RecursionError):
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Malformed JSON"}}
        if response is not None:
            print(encode(response), flush=True)
        if len(line) > LIMIT:
            return 3
