"""Small, closed interface for reviewed, synthetic or caller-supplied data."""
from dataclasses import dataclass
import hashlib
import json
import math
import re
from typing import Callable


class Refused(ValueError):
    """A user-correctable input or policy problem."""


@dataclass(frozen=True)
class Route:
    description: str
    source: str
    kind: str
    compute: Callable
    validate: Callable
    input_schema: dict


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def fields(args, required, optional=()):
    if (type(args) is not dict or set(required) - args.keys()
            or args.keys() - set(required) - set(optional)):
        raise Refused("Missing or unexpected input fields. See the route schema.")
    if len(canonical(args)) > 32768:
        raise Refused("Split the input into smaller sections (32 KiB per operation).")
    return args


def load_json(data):
    def unique(pairs):
        value = dict(pairs)
        if len(value) != len(pairs):
            raise Refused("Duplicate JSON keys are ambiguous.")
        return value
    def invalid(_):
        raise Refused("Expected finite JSON numbers.")
    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid)


SENSITIVE = re.compile(
    r"(?:-----BEGIN [A-Z ]*PRIVATE KEY|(?:gh[pousr]_|github_pat_|sk-)[\w-]{12,}"
    r"|AKIA[A-Z0-9]{16}|https?://[^/\s]+@|\bbearer\s+\S+"
    r"""|\b(?:password|api[_ -]?key|access[_ -]?token|secret|token|credential|authorization|cookie|private[_ -]?key)["']?\s*[:=]\s*\S)""", re.I)


def inspect_input(value, depth=0):
    if depth > 16:
        raise Refused("Input nesting exceeds the safety limit.")
    if type(value) is dict:
        for key, item in value.items():
            if not isinstance(key, str) or key in {"$ref", "constructor", "__proto__", "prototype"} or re.search(
                r"password|api[_ -]?key|token|secret|credential|authorization|cookie|private[_ -]?key", key, re.I
            ):
                raise Refused("Remove reserved fields and credentials.")
            inspect_input(key, depth + 1)
            inspect_input(item, depth + 1)
    elif type(value) is list:
        for item in value:
            inspect_input(item, depth + 1)
    elif type(value) is str:
        if SENSITIVE.search(value) or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\u202a-\u202e\u2066-\u2069]", value):
            raise Refused("Remove sensitive values or unsupported control characters.")
    elif type(value) in (float, int):
        if abs(value) > 1e100 or not math.isfinite(value):
            raise Refused("Use finite bounded numbers.")
    elif value is not None and type(value) is not bool:
        raise Refused("Use JSON values.")
