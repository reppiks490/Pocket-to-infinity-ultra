"""Run one reviewed spreadsheet function in an isolated, bounded local Node process."""
from functools import lru_cache, partial
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
FUNCTIONS = json.loads((ROOT / "functions.json").read_bytes())
INPUT_LIMIT = 8192
TIMEOUT = 2.5
RUNTIME_FILES = ("runner.cjs", "vendor/formula.cjs", "functions.json", "evaluate.js")


def _environment():
    # Windows requires SystemRoot for some runtime calls. Parent process options,
    # module paths, locale settings and user credentials must not enter the child.
    env = {"TZ": "UTC", "LANG": "C", "LC_ALL": "C"}
    if os.name == "nt" and "SystemRoot" in os.environ:
        env["SystemRoot"] = os.environ["SystemRoot"]
    return env


@lru_cache(maxsize=1)
def _node():
    binary = shutil.which("node")
    if not binary:
        return None
    try:
        proc = subprocess.run([binary, "--version"], timeout=TIMEOUT, env=_environment(),
                              capture_output=True, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    version = re.fullmatch(rb"v(\d+)\.\d+\.\d+\s*", proc.stdout)
    return str(Path(binary).resolve()) if version and int(version[1]) >= 24 else None


def available():
    return _node() is not None


def calculate(name, arguments):
    if name not in FUNCTIONS or type(arguments) is not dict or set(arguments) != {"args"}:
        raise ValueError("Expected a registered formula and an args field")
    args = arguments["args"]
    if type(args) is not list or len(args) not in FUNCTIONS[name]["arities"]:
        raise ValueError("Unsupported argument count")
    try:
        payload = json.dumps({"name": name, "args": args}, ensure_ascii=False,
                             allow_nan=False, separators=(",", ":")).encode()
    except (UnicodeError, TypeError, RecursionError, ValueError):
        raise ValueError("Expected finite JSON cells and valid Unicode") from None
    if len(payload) > INPUT_LIMIT:
        raise ValueError("Spreadsheet input exceeds 8192 UTF-8 bytes")
    binary = _node()
    if not binary:
        raise ValueError("Spreadsheet formulas require local Node.js 24 or later")
    command = [binary, "--permission", "--disable-proto=throw", "--no-addons",
               "--disallow-code-generation-from-strings", "--max-old-space-size=64", "--no-warnings"]
    command.extend(f"--allow-fs-read={ROOT / filename}" for filename in RUNTIME_FILES)
    try:
        result = subprocess.run([*command, str(ROOT / "runner.cjs")], input=payload, cwd=ROOT,
                                env=_environment(), timeout=TIMEOUT, capture_output=True)
    except subprocess.TimeoutExpired:
        raise ValueError("Spreadsheet calculation exceeded its wall-clock budget") from None
    except OSError:
        raise ValueError("Spreadsheet runtime could not start") from None
    if len(result.stdout) > 16384:
        raise ValueError("Spreadsheet result exceeded its output budget")
    try:
        reply = json.loads(result.stdout)
    except (ValueError, UnicodeError):
        raise ValueError("Spreadsheet runtime did not return a checked result") from None
    if type(reply) is dict and type(reply.get("error")) is str:
        raise ValueError(reply["error"][:120])
    if result.returncode or type(reply) is not dict or set(reply) != {"formula", "value"} or reply["formula"] != name:
        raise ValueError("Spreadsheet runtime returned an invalid response")
    return reply


SCALAR = {"type": ["number", "boolean", "string", "null"], "maxLength": 256,
          "minimum": -1e12, "maximum": 1e12}
CELLS = {"type": "array", "maxItems": 64, "items": SCALAR}
RANGE = {"type": "array", "maxItems": 64, "items": {"anyOf": [CELLS, SCALAR]}}


def _schema(spec):
    positions = []
    for kinds in spec["types"]:
        scalar_types = [kind for kind in kinds if kind != "array"]
        scalar = dict(SCALAR, type=scalar_types)
        if "array" in kinds:
            positions.append({"anyOf": [scalar, RANGE]} if scalar_types else RANGE)
        else:
            positions.append(scalar)
    arities = spec["arities"]
    arguments = {"type": "array", "minItems": min(arities), "maxItems": max(arities),
                 "prefixItems": positions, "items": False}
    if len(arities) != max(arities) - min(arities) + 1:
        arguments["anyOf"] = [{"type": "array", "minItems": size, "maxItems": size,
                               "prefixItems": positions[:size], "items": False}
                              for size in arities]
    return {"type": "object", "additionalProperties": False, "required": ["args"],
            "properties": {"args": arguments}}


def route_name(name):
    return "sheet." + name.lower().replace(".", "_")


TOOLS = {route_name(name): (f"{name} spreadsheet function. {spec['description']}",
                            _schema(spec), partial(calculate, name))
         for name, spec in FUNCTIONS.items()}
EXAMPLES = {route_name(name): {"args": spec["example"]} for name, spec in FUNCTIONS.items()}
