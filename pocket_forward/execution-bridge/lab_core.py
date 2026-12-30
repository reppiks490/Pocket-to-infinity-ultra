"""Pocket portable extensions. Only statically imported, reviewed Python functions.
The decorator publishes a closed input schema and an executable example per route.
"""
from __future__ import annotations

import base64
import hashlib
import inspect
import json
import math
import re
from dataclasses import dataclass
from typing import get_args, get_origin, get_type_hints
from pocket_executor import Refused, Route, canonical, MAX_INPUT

TOOLS = {}
MAX_RESULT = 120 * 1024
MAX_ARTIFACT = 85 * 1024


def require(condition, reason="Invalid input"):
    if not condition:
        raise Refused(reason)


def artifact(name, mime, data, **metadata):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", name), "Invalid filename")
    require(re.fullmatch(r"[A-Za-z0-9.+-]+/[A-Za-z0-9.+-]+(?:; *charset=utf-8)?", mime, re.I),
            "Invalid MIME type")
    raw = data.encode("utf-8") if isinstance(data, str) else bytes(data)
    require(0 < len(raw) <= MAX_ARTIFACT, "File exceeds 85 KiB. Use fewer rows or shorter text.")
    return {**metadata, "file": {"name": name, "mime": mime,
                                 "base64": base64.b64encode(raw).decode("ascii")},
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def shape(t):
    if t == list or get_origin(t) is list:
        return {"type":"array", "maxItems":512, "items":shape(get_args(t)[0]) if get_args(t) else {}}
    if t == dict or get_origin(t) is dict:
        return {"type":"object","maxProperties":512}
    if t in (float, int):
        return {"type":"integer" if t is int else "number","minimum":-10**12,"maximum":10**12}
    if t is str:
        return {"type":"string","maxLength":MAX_INPUT}
    if t is bool:
        return {"type":"boolean"}
    raise TypeError(f"Unsupported portable contract {t}")


def inspect_value(v, rule, path, depth=0):
    require(depth <= 14, "Input nesting exceeds 14 levels")
    want = rule.get("type")
    actual = {int:"integer",float:"number",bool:"boolean",str:"string",
              list:"array",dict:"object",type(None):"null"}.get(type(v))
    require(actual and (not want or actual == want or want == "number" and actual == "integer"),
            f"{path} must be {want or 'JSON'}")
    if actual in ("integer","number"):
        require(abs(v) <= 10**12 and math.isfinite(v), f"{path} requires a finite value up to 1e12")
    elif actual == "array":
        require(len(v) <= 512, f"{path} has over 512 entries")
        for i,item in enumerate(v):
            inspect_value(item,rule.get("items",{}),f"{path}[{i}]",depth+1)
    elif actual == "object":
        require(len(v) <= 512, "Too many fields")
        for key,item in v.items():
            require(type(key) is str and key not in ("__proto__", "constructor","prototype","$ref"),
                    "Invalid object key")
            inspect_value(item, {}, path+".item",depth+1)


@dataclass(frozen=True)
class Operation:
    name: str
    description: str
    fn: object
    example: dict
    expected: dict
    schema: dict

    def validate(self, args):
        require(isinstance(args,dict), "Supply a JSON object")
        props = self.schema["properties"]
        missing = set(self.schema["required"]) - args.keys()
        require(not missing, "Missing fields: "+", ".join(sorted(missing)))
        require(args.keys() <= props.keys(), "Allowed fields: "+", ".join(props))
        try:
            raw=canonical(args)
            require(len(raw)<=MAX_INPUT,"Input exceeds 32 KiB")
            detached=json.loads(raw)
        except (OverflowError, UnicodeError, RecursionError, TypeError, ValueError) as exc:
            if isinstance(exc,Refused):
                raise
            raise Refused("Use finite JSON values and valid Unicode") from None
        for k,v in detached.items():
            inspect_value(v,props[k],k)
        return detached

    def execute(self, args, _http):
        try:
            result=self.fn(**args)
            require(type(result) is dict and result, "Operation returned no data")
            require(len(canonical(result))<=MAX_RESULT, "Output exceeds 120 KiB. Reduce input size.")
            return result
        except Refused:
            raise
        except (ValueError, TypeError, ArithmeticError, KeyError, IndexError, RecursionError):
            raise Refused("Check value ranges and structure against the example.") from None


def tool(name, description, example, expected):
    def register(fn):
        require(name not in TOOLS and re.fullmatch(r"[a-z][a-z0-9_.-]{2,80}", name),
                "Duplicate or invalid route "+name)
        hints=get_type_hints(fn)
        fields={}
        required=[]
        for k,p in inspect.signature(fn).parameters.items():
            fields[k]=shape(hints[k])
            if p.default is inspect.Parameter.empty:
                required.append(k)
            else:
                fields[k]["default"]=p.default
        schema={"type":"object","required":required,"properties":fields,"additionalProperties":False}
        TOOLS[name]=Operation(name,description,fn,example,expected,schema)
        return fn
    return register


def routes():
    # Fixed allowlist. Files, entry points and external providers cannot be selected by input.
    import lab_operations
    import lab_learning
    import lab_layout
    import lab_solver
    import lab_sheet
    import lab_mapping
    import lab_terrain
    import lab_transit
    import lab_knowledge
    import lab_tree
    import lab_sky
    import lab_features
    import lab_rea
    import lab_capsules
    import lab_archive
    import lab_science
    import lab_dynamics
    import lab_engineering
    import lab_files
    import lab_colorwork
    import lab_artstudio
    import lab_presentation
    import lab_readers
    import lab_tables
    import lab_delimited
    import lab_png
    import lab_fieldwork
    import lab_agenda
    import lab_insights
    import lab_cutroom
    import lab_cashbook
    import lab_timeline
    import lab_manuscript
    import lab_timeline
    return {key:Route(op.description, "Pocket portable lab 1.0", "local_compute", op.execute,
                      op.validate, input_schema=op.schema) for key,op in TOOLS.items()}
