"""Plan a Pocket task locally. Pass a JSON request on stdin, or use --goal
and optionally pipe a JSON inputs object. Public reads stay disabled.

  echo '{"values":[3,4,8]}' | python3 -I -B task_cli.py --goal 'Analyze data'
  python3 -I -B task_cli.py --execute --emit draft < request.json > report.md

The default output is the JSON plan or result with receipts. --emit writes
only a completed artifact in UTF-8. Patched lines use LF endings. Exit codes
are 0 for success, 1 for incomplete or missing output, 2 for invalid input.
"""
import argparse
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from pocket_executor import Executor, ProviderError, canonical
from security_boundary import MAX_FRAME_BYTES, parse_frame
from task_intelligence import run_task


def offline(*args, **kwargs):
    raise ProviderError("No network transport in the offline CLI")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # Invalid command arguments may contain sensitive values.
        self.exit(2, "Invalid options or JSON input. See --help.\n")


def main():
    parser = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                    allow_abbrev=False)
    parser.add_argument("--goal", help="Plain task goal. Supply only inputs on stdin.")
    parser.add_argument("--execute", action="store_true", help="Authorize local execution.")
    parser.add_argument("--emit", choices=["file", "html", "draft", "csv", "patched_lines"])
    args = parser.parse_args()
    if args.emit and not args.execute:
        parser.exit(2, "--emit requires --execute.\n")
    try:
        data = b"" if sys.stdin.isatty() and args.goal is not None else sys.stdin.buffer.read(MAX_FRAME_BYTES + 1)
        if args.goal is None:
            request = parse_frame(data)
        else:
            request = {"goal": args.goal, "inputs": parse_frame(data) if data else {}}
        if not isinstance(request, dict):
            raise ValueError()
    except (ValueError, RecursionError, OSError):
        parser.error("input")

    # Narrow supplied permissions. An explicit denial always takes precedence.
    permissions = request.get("permissions")
    if isinstance(permissions, dict) and permissions.get("allow_public_reads") is True:
        permissions["allow_public_reads"] = False
    if args.execute:
        request.setdefault("execute_authorized", True)
    result = run_task(Executor(http=offline), request, "execute" if args.execute else "plan")
    status = result["status"]
    if status == "TASK_PLANNED":
        result["next_action"] = "Review the plan and repeat with --execute to authorize local computation."
    elif "allow_public_reads" in result["permission_gates"]:
        result["next_action"] = "Public reads require a separately authorized Pocket MCP session."
    if args.emit:
        artifact = result["artifact"]
        if status != "TASK_EXECUTED" or args.emit not in artifact:
            parser.exit(1, f"{status}. Requested artifact unavailable. Omit --emit to inspect receipts.\n")
        value = artifact[args.emit]
        if args.emit == "patched_lines":
            value = "".join(line + "\n" for line in value)
        if args.emit == "file":
            import base64
            sys.stdout.buffer.write(base64.b64decode(value["file"]["base64"],validate=True))
        else:
            sys.stdout.buffer.write(value.encode("utf-8"))
    else:
        sys.stdout.buffer.write(canonical(result) + b"\n")
    return 0 if status in ("TASK_PLANNED", "TASK_EXECUTED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
