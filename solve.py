"""Portable Pocket task CLI and stdio MCP entry point. Python standard library only."""
import argparse
import hashlib
import os
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from ultra.local import dispatch
from ultra.local.contracts import Refused, canonical
from ultra.task_mcp import MAX_FRAME, bundle, examples, parse, routes, serve, solve


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("Invalid command.")


def arguments():
    parser = Parser(description="Complete bounded offline tasks. Use examples to see supported inputs.",
                    allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    task = sub.add_parser("task", allow_abbrev=False, help="Read a JSON task with goal and inputs on stdin")
    source = task.add_mutually_exclusive_group()
    source.add_argument("--ask", metavar="QUESTION", help="Ask about the pinned offline knowledge tables")
    source.add_argument("--example", metavar="NAME", help="Use a bundled task instead of stdin")
    task.add_argument("--run", action="store_true", help="Authorize local execution, default plan only")
    task.add_argument("--bundle", type=Path, help="Create a new ZIP with verified receipt and reports")
    sub.add_parser("examples", help="Show task examples").add_argument("name", nargs="?")
    sub.add_parser("routes", help="Find local route schemas").add_argument("query", nargs="?", default="")
    route = sub.add_parser("execute", allow_abbrev=False, help="Check one route using JSON arguments on stdin")
    route.add_argument("route", metavar="ID")
    route.add_argument("--run", action="store_true", help="Authorize local execution, default check only")
    sub.add_parser("verify", help="Verify a local report ZIP without extracting").add_argument("path", type=Path)
    sub.add_parser("serve", help="Start the offline MCP server on stdin/stdout")
    return parser.parse_args()


def read_object():
    obj = parse(sys.stdin.buffer.read(MAX_FRAME + 1))
    if type(obj) is not dict:
        raise ValueError("Missing JSON object.")
    return obj


def emit(result):
    sys.stdout.buffer.write(canonical(result) + b"\n")
    return {"INVALID_INPUT": 2, "TASK_BLOCKED": 3, "REFUSED": 3, "INVALID": 3,
            "FAILED": 4, "TASK_PARTIAL": 4}.get(result.get("status"), 0)


def task(args):
    if args.ask is not None:
        request = {"goal":args.ask, "inputs":{}}
    else:
        request = examples(args.example) if args.example is not None else read_object()
    if args.run:
        if request.setdefault("execute_authorized", True) is not True:
            return {"status": "TASK_BLOCKED", "attempted": False,
                    "reason": "The request does not authorize local execution."}
    elif args.bundle is not None:
        raise Refused("Creating a report requires --run.")
    else:
        # An input document on its own cannot authorize CLI execution.
        if type(request.get("execute_authorized", False)) is not bool:
            raise Refused("Authorization must be a boolean.")
        request["execute_authorized"] = False
    if args.bundle is not None and os.path.lexists(args.bundle):
        raise Refused("Choose a new ZIP path. Existing files are never replaced.")
    files = {}
    result = solve(request, files=files)
    if args.bundle is not None and result.get("status") in ("TASK_EXECUTED", "TASK_PARTIAL"):
        if not files:
            return result
        blob = bundle(files, result)
        # O_EXCL protects existing files and symlinks even if another writer raced us.
        with os.fdopen(os.open(args.bundle, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
            out.write(blob)
        result = dict(result, bundle={"bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest()})
    return result


def main():
    try:
        args = arguments()
        if args.command == "serve":
            return serve()
        if args.command == "examples":
            return emit(examples(args.name))
        if args.command == "routes":
            return emit(routes(args.query))
        if args.command == "execute":
            return emit(dispatch(args.route, read_object(), run=args.run))
        if args.command == "verify":
            from ultra.bundle import MAX_ZIP, verify
            if args.path.is_symlink() or not args.path.is_file():
                raise Refused("Choose a regular report ZIP.")
            with args.path.open("rb") as stream:
                blob = stream.read(MAX_ZIP + 1)
            return emit(verify(blob))
        return emit(task(args))
    except Refused as exc:
        return emit({"status": "REFUSED", "reason": str(exc)})
    except (ValueError, OverflowError, RecursionError):
        return emit({"status": "INVALID_INPUT", "reason": "Check command syntax and supply one UTF-8 JSON object."})
    except OSError:
        return emit({"status": "FAILED", "reason": "Could not read or create the local artifact."})
    except Exception:
        return emit({"status": "FAILED", "reason": "Check the reviewed source and local task installation."})


if __name__ == "__main__":
    raise SystemExit(main())
