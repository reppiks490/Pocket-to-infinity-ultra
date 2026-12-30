"""Build a data-only specialization of a fixed Python validator and audit it offline."""
import hashlib
import json
import math
import re

from .contracts import Refused, Route, canonical, fields, inspect_input


FIELD = r"^[A-Za-z][A-Za-z0-9_]{0,31}$"
TYPES = ("bool", "int", "number", "text")

# The sole varying expression is a quoted JSON string. No caller values become
# identifiers, expressions, test code, paths or imports. Input records stay out.
HEADER = '''"""Pocket record validator. Standard library only.

Run with --self-test, or supply a JSON array of objects on standard input.
Exit 0 means all valid, 1 means some invalid, 2 means input or usage error.
Use validate(record) directly to get a list of error codes.
"""
import json
import math
import sys


SCHEMA = json.loads('''

BODY = r''')


def validate(record):
    if type(record) is not dict:
        return ["OBJECT"]
    errors = ["UNKNOWN"] if record.keys() - SCHEMA.keys() else []
    for name, rule in SCHEMA.items():
        if name not in record:
            if rule.get("required", True):
                errors.append(name + ":REQUIRED")
            continue
        value = record[name]
        kind = rule["type"]
        if kind == "number":
            typed = type(value) is int or (type(value) is float and math.isfinite(value))
        else:
            typed = type(value) is {"bool": bool, "int": int, "text": str}[kind]
        if not typed:
            errors.append(name + ":TYPE")
            continue
        size = len(value) if kind == "text" else value
        if ("min" in rule and size < rule["min"]) or ("max" in rule and size > rule["max"]):
            errors.append(name + ":RANGE")
        elif "choices" in rule and value not in rule["choices"]:
            errors.append(name + ":CHOICE")
    return errors


def example(rule):
    if "choices" in rule:
        return rule["choices"][0]
    if rule["type"] == "bool":
        return False
    if rule["type"] == "text":
        return "x" * rule.get("min", 0)
    return rule.get("min", min(0, rule.get("max", 0)))


def self_test():
    row = {name: example(rule) for name, rule in SCHEMA.items()}
    cases = [(row, []), ({**row, "__extra": 1}, ["UNKNOWN"]), ([], ["OBJECT"])]
    for name, rule in SCHEMA.items():
        missing = row.copy()
        del missing[name]
        cases.append((missing, [name + ":REQUIRED"] if rule.get("required", True) else []))
        # Reject implicit coercions, especially true as 1.
        wrong = {"int": True, "number": False, "bool": 1, "text": 0}[rule["type"]]
        cases.append(({**row, name: wrong}, [name + ":TYPE"]))
        for bound, delta in (("min", -1), ("max", 1)):
            if bound in rule:
                n = rule[bound] + delta
                if rule["type"] == "text" and n < 0:
                    continue
                value = "x" * n if rule["type"] == "text" else n
                cases.append(({**row, name: value}, [name + ":RANGE"]))
    for index, (record, expected) in enumerate(cases, 1):
        if validate(record) != expected:
            raise AssertionError("Self-test failed at case " + str(index))
    return len(cases)


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate field.")
    return data


def reject_constant(_):
    raise ValueError("Non-finite literal.")


def main():
    if sys.argv[1:] == ["--self-test"]:
        print(json.dumps({"passed": self_test()}))
        return 0
    if len(sys.argv) != 1:
        return 2
    try:
        raw = sys.stdin.buffer.read(1048577)
        if len(raw) > 1048576:
            raise ValueError()
        rows = json.loads(raw.decode("utf8"), object_pairs_hook=unique, parse_constant=reject_constant)
        if type(rows) is not list or not 1 <= len(rows) <= 1000:
            raise ValueError()
    except (ValueError, RecursionError, OverflowError):
        print(json.dumps({"error": "Expected 1 to 1000 records in a UTF-8 JSON array, at most 1 MiB."}))
        return 2
    checks = []
    for i, row in enumerate(rows, 1):
        errors = validate(row)
        checks.append({"row": i, "valid": not errors, "errors": errors})
    accepted = sum(c["valid"] for c in checks)
    print(json.dumps({"accepted": accepted, "rejected": len(rows) - accepted, "checks": checks}))
    return int(accepted != len(rows))


if __name__ == "__main__":
    raise SystemExit(main())
'''


def require(test, reason):
    if not test:
        raise Refused(reason)


def encoded(schema):
    return json.dumps(schema, allow_nan=False, ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def render_source(schema, records=None):
    """Records are used for the independent comparison and never embedded."""
    return HEADER + repr(encoded(schema)) + BODY


def verified_source(source):
    """Accept only a byte-identical instance of this reviewed template, without running it."""
    if (type(source) is not str or not source.startswith(HEADER) or not source.endswith(BODY)
            or len(source) > len(HEADER)+len(BODY)+8400):
        return False
    literal = source[len(HEADER):-len(BODY)]
    # Only an ASCII string literal can be a canonical schema. No arbitrary expressions.
    if len(literal) < 2 or literal[0] not in ("'", '"') or not literal.isascii():
        return False
    try:
        # The template uses repr() on canonical ASCII JSON. Only the delimiters
        # need unquoting. Require the exact original literal in a final round trip.
        if literal[0] != literal[-1]:
            return False
        decoded = bytearray()
        i = 1
        while i < len(literal)-1:
            if literal[i] == chr(92):
                i += 1
                if i >= len(literal)-1 or literal[i] not in (literal[0], chr(92)):
                    return False
            elif literal[i] == literal[0]:
                return False
            decoded.append(ord(literal[i]))
            i += 1
        schema = json.loads(decoded.decode('ascii'))
        validate_inputs({"schema":schema,"records":[{}]})
        return source == render_source(schema)
    except (TypeError, ValueError, OverflowError, RecursionError, KeyError):
        return False


def conforms(value, rule):
    """Positive membership predicate used for projected outcomes during generation."""
    kind = rule["type"]
    if type(value) not in {"bool": (bool,), "int": (int,), "text": (str,), "number": (int, float)}[kind]:
        return False
    if type(value) is float and not math.isfinite(value):
        return False
    measure = len(value) if kind == "text" else value
    return (rule.get("min", measure) <= measure <= rule.get("max", measure)
            and ("choices" not in rule or value in rule["choices"]))


def validate_inputs(args, audit=False):
    fields(args, ["schema", "records"] + (["source", "expected"] if audit else []))
    inspect_input(args)
    schema, records = args["schema"], args["records"]
    require(type(schema) is dict and 1 <= len(schema) <= 24 and len(encoded(schema)) <= 4096,
            "Provide 1 to 24 named fields in at most 4096 ASCII-serialized bytes.")
    for name, rule in schema.items():
        require(re.fullmatch(FIELD, name), "Use simple field names beginning with a letter.")
        fields(rule, ["type"], ["min", "max", "choices", "required"])
        kind = rule["type"]
        require(kind in TYPES and type(rule.get("required", True)) is bool,
                "Use bool, int, number or text, with an optional required boolean.")
        for key in ("min", "max"):
            if key not in rule:
                continue
            value = rule[key]
            if kind == "text":
                require(type(value) is int and 0 <= value <= 4096, "Use text length bounds between 0 and 4096.")
            else:
                require(kind != "bool" and conforms(value, {"type": kind}) and abs(value) <= 10**12,
                        "Use numeric bounds matching the field type, up to one trillion in magnitude.")
        require(rule.get("min", -math.inf) <= rule.get("max", math.inf), "Minimum exceeds maximum.")
        if "choices" in rule:
            values = rule["choices"]
            require(type(values) is list and 1 <= len(values) <= 16
                    and all(conforms(v, rule) for v in values) and len(set(values)) == len(values),
                    "Supply 1 to 16 distinct typed choices within the field bounds.")
    require(type(records) is list and 1 <= len(records) <= 64 and
            all(type(row) is dict and len(row) <= 48 for row in records),
            "Supply 1 to 64 sample record objects of at most 48 fields each.")
    if audit:
        expected = args["expected"]
        require(type(args["source"]) is str and type(expected) is list and len(expected) == len(records)
                and all(type(b) is bool for b in expected), "Expect source text and one boolean per record.")
    # Ensure even the worst-case generated audit input fits in a downstream operation.
    require(len(canonical(dict(schema=schema, records=records, source=render_source(schema),
                               expected=[False] * len(records)))) <= 32768,
            "Reduce sample or schema size so the generated validator can be audited.")
    return args


def details(schema, expected, source):
    bounds = sum(("max" in r) + ("min" in r and (r["type"] != "text" or r["min"] > 0))
                 for r in schema.values())
    return {"source_sha256": hashlib.sha256(source.encode("utf8")).hexdigest(), "expected": expected,
            "accepted": sum(expected), "rejected": len(expected) - sum(expected),
            "self_tests": 3 + 2 * len(schema) + bounds}


def build(args, _):
    schema, rows = args["schema"], args["records"]
    required = {name for name, rule in schema.items() if rule.get("required", True)}
    expected = [required <= row.keys() <= schema.keys() and
                all(conforms(v, schema[key]) for key, v in row.items()) for row in rows]
    source = render_source(schema)
    return dict(source=source, **details(schema, expected, source))


def review_row(schema, row):
    """Separate error-oriented oracle. Does not use the generator's acceptance predicate."""
    errors = ["UNKNOWN"] if any(name not in schema for name in row) else []
    for name in sorted(schema):
        rule = schema[name]
        if name not in row:
            if rule.get("required", True):
                errors.append(name + ":REQUIRED")
            continue
        value = row[name]
        kind = rule["type"]
        actual = {bool: "bool", int: "int", str: "text", float: "number"}.get(type(value))
        if actual != kind and not (kind == "number" and actual == "int"):
            errors.append(name + ":TYPE")
            continue
        measurement = len(value) if actual == "text" else value
        if measurement < rule.get("min", -math.inf) or measurement > rule.get("max", math.inf):
            errors.append(name + ":RANGE")
        elif "choices" in rule and not any(v == value for v in rule["choices"]):
            errors.append(name + ":CHOICE")
    return errors


def audit(args, _):
    schema, source = args["schema"], args["source"]
    issues = []
    # Bind the candidate to the complete trusted template, including its data literal.
    # Do not parse, import, evaluate or run supplied source.
    if source != HEADER + repr(encoded(schema)) + BODY:
        issues.append("SOURCE_MISMATCH")
    checks = []
    for index, row in enumerate(args["records"], 1):
        errors = review_row(schema, row)
        checks.append({"row": index, "valid": not errors, "errors": errors})
    expected = [c["valid"] for c in checks]
    if expected != args["expected"]:
        issues.append("EXAMPLE_MISMATCH")
    return dict(valid=not issues, issues=issues, checks=checks, **details(schema, expected, source))


def routes():
    rule = {"type": "object", "required": ["type"], "additionalProperties": False,
            "properties": {"type": {"enum": list(TYPES)}, "required": {"type": "boolean", "default": True},
                           "min": {"type": "number"}, "max": {"type": "number"},
                           "choices": {"type": "array", "minItems": 1, "maxItems": 16, "uniqueItems": True}}}
    base = {"schema": {"type": "object", "minProperties": 1, "maxProperties": 24,
                       "propertyNames": {"pattern": FIELD}, "additionalProperties": rule},
            "records": {"type": "array", "minItems": 1, "maxItems": 64, "items": {"type": "object"}}}
    check = dict(base, source={"type": "string"}, expected={"type": "array", "items": {"type": "boolean"}})
    specs = {
        "dev.build_validator": ("Generate a Python record validator with self-tests. Bounds include endpoints "
                                "and measure text length. Sample records stay out of source.", base, build),
        "dev.check_validator": ("Verify a generated validator byte for byte and independently audit record "
                                "predictions without running supplied source.", check, audit),
    }
    return {name: Route(description, "Pocket validator builder", "local_compute", compute,
                        lambda data, check=(compute is audit): validate_inputs(data, check),
                        dict(type="object", properties=props, required=list(props), additionalProperties=False))
            for name, (description, props, compute) in specs.items()}
