"""Shared, bounded JSON contracts for portable local computations.

The registry contains functions written in source. No route accepts executable
input, paths to read, dispatch destinations or credentials. JavaScript receives
the same contracts at build time. Test oracles are excluded from the JS build.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Callable

from pocket_executor import Refused, ProviderError, Route, canonical


def need(ok, message):
    if not ok:
        raise Refused(message)


def num(lo=-1e12, hi=1e12):
    return dict(type="number", minimum=lo, maximum=hi)


def integer(lo=0, hi=1_000_000):
    return dict(type="integer", minimum=lo, maximum=hi)


def text(hi=256, lo=1):
    return dict(type="string", minLength=lo, maxLength=hi)


def choice(*values):
    return dict(type="string", enum=list(values))


def arr(items, hi=512, lo=1):
    return dict(type="array", items=items, minItems=lo, maxItems=hi)


def obj(**props):
    return {"type": "object", "properties": {k.rstrip("?"): v for k, v in props.items()},
            "required": [k for k in props if not k.endswith("?")], "additionalProperties": False}


N = num()
P = num(1e-12)
Z = num(0)
U = num(0, 1)
I = integer()
S = text()
T = text(16000)
B = {"type": "boolean"}
V = arr(N)
STRINGS = arr(S)
ANY = {}
SCALAR = {"type": ["number", "string", "null", "boolean"]}
FILE = obj(name=text(128), mime=text(180), base64=text(850000, 0))
TYPES = {"n": {"type": "number"}, "i": {"type": "integer"}, "b": B, "s": {"type": "string"},
         "a": {"type": "array"}, "o": {"type": "object"}, "f": FILE, "*": ANY}
for k in ("n", "s", "i", "o", "b"):
    TYPES[k + "s"] = {"type": "array", "items": TYPES[k]}
    TYPES[k + "?"] = {"type": [TYPES[k]["type"], "null"]}


def outputs(spec):
    if isinstance(spec, str):
        fields = [field.split(":") for field in spec.split()]
        spec = {k: TYPES[t] for k, t in fields}
        if len(fields) != len(spec):
            raise ValueError("Duplicate result key")
    return obj(**spec)


def normalize(value, schema):
    if schema.get("type") == "integer":
        return int(value)
    if isinstance(value, dict):
        props = schema.get("properties", {})
        return {k: normalize(v, props.get(k, {})) for k, v in value.items()}
    if isinstance(value, list):
        return [normalize(v, schema.get("items", {})) for v in value]
    return value


def check_json(value, schema, path="$", depth=0):
    need(depth <= 24, "Nesting exceeds 24 levels")
    t = type(value)
    kind = {list: "array", dict: "object", int: "number", float: "number",
            str: "string", bool: "boolean", type(None): "null"}.get(t)
    want = schema.get("type")
    kinds = want if isinstance(want, list) else [want]
    if kind == "number":
        need(abs(value) <= 1e300 and math.isfinite(value), path + " must be finite")
        if "integer" in kinds and float(value).is_integer() and abs(value) < 2**53:
            kind = "integer"
    need(kind and (want is None or kind in kinds), path + " expected " + str(want))
    if "enum" in schema:
        need(value in schema["enum"], path + " expected one of " + ", ".join(schema["enum"]))
    if t in (int, float):
        need(schema.get("minimum", -1e300) <= value <= schema.get("maximum", 1e300),
             path + " outside range")
    elif t is str:
        need(schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", 1000000),
             path + " invalid text length")
        value.encode("utf-8")
    elif t is list:
        need(schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", 50000),
             path + " invalid item count")
        for i, item in enumerate(value):
            check_json(item, schema.get("items", {}), f"{path}[{i}]", depth + 1)
    elif t is dict:
        props = schema.get("properties", {})
        for key in schema.get("required", ()):
            need(key in value, f"{path}.{key} is required")
        for key, item in value.items():
            need(type(key) is str and len(key) <= 256 and key not in
                 ("__proto__", "prototype", "constructor"), "Unsupported object key")
            need(schema.get("additionalProperties", True) or key in props, path + " has unexpected fields")
            child = path + "." + key if key in props else path + ".*"
            check_json(item, props.get(key, {}), child, depth + 1)


@dataclass(frozen=True)
class Operation:
    name: str
    description: str
    inputs: dict
    results: dict
    example: dict
    expected: dict
    compute: Callable

    def validate(self, args):
        try:
            data = canonical(args)
            need(len(data) <= 32768, "Input exceeds 32768 UTF-8 bytes")
            check_json(args, self.inputs)
            return normalize(json.loads(data), self.inputs)
        except Refused:
            raise
        except (ValueError, TypeError, RecursionError, OverflowError):
            raise Refused("Use finite UTF-8 JSON within the input bounds") from None

    def call(self, args, http=None):
        # Only explicit execute reaches the algorithm. No use of the HTTP hook.
        try:
            # JSON round trip also guarantees no mutation of caller-owned values.
            result = self.compute(**json.loads(canonical(args)))
        except Refused:
            raise
        except (ArithmeticError, IndexError, KeyError, TypeError, ValueError, RecursionError):
            raise Refused("Check field relationships, numeric domain and data format") from None
        try:
            check_json(result, self.results)
            need(len(canonical(result)) <= 1000000, "Output exceeds limit")
        except (TypeError, ValueError, OverflowError, RecursionError):
            raise ProviderError("Result failed its output contract or size bound") from None
        return result


OPS: dict[str, Operation] = {}


def route(name, description, inputs, results, example, expected):
    """Declare a single operation with an example and independently specified anchor facts."""
    def register(fn):
        if name in OPS or not re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*", name):
            raise ValueError("Invalid or duplicate operation " + name)
        if not expected or not description or not example:
            raise ValueError("Missing evidence " + name)
        OPS[name] = Operation(name, description, obj(**inputs), outputs(results), example, expected, fn)
        return fn
    return register


def routes():
    return {k: Route(op.description, "Pocket Workbench · local", "local_compute",
                     op.call, op.validate, input_schema=json.loads(canonical(op.inputs)))
            for k, op in OPS.items()}


def portable(*declaration):
    """One source for arithmetic kernels. JavaScript is emitted only at build time.

    The build rejects syntax outside scripts/workbench_arithmetic.py. The
    installed Python runtime calls the function directly. Nothing is compiled
    or interpreted from user inputs.
    """
    def register(fn):
        fn.portable_arithmetic=True
        return route(*declaration)(fn)
    return register


KERNELS = {}


def kernel(fn):
    """Share a private arithmetic helper between @portable functions."""
    if fn.__name__ in KERNELS:
        raise ValueError('Duplicate numerical helper')
    KERNELS[fn.__name__]=fn
    return fn
