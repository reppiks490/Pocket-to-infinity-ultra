"""Lattice L01: bounded, observed JSON-record shape migration report."""
import json
import math
import sys
from collections import Counter

MAX_BYTES = 1_048_576
MAX_RECORDS = 1_000
MAX_FIELDS = 128
MAX_KEY_BYTES = 128
MAX_TEXT_BYTES = 4_096
MAX_INTEGER = (1 << 53) - 1
EMPTY = "uncomparable_empty_snapshot"


class InputError(ValueError):
    """A malformed or out-of-contract input; never contains input values."""


def _bounded_text(value, limit, label):
    if type(value) is not str:
        raise InputError(label + " must be a string")
    if len(value) > limit:
        raise InputError(label + " exceeds UTF-8 byte limit")
    try:
        length = len(value.encode("utf-8", "strict"))
    except UnicodeError:
        raise InputError(label + " contains invalid Unicode") from None
    if length > limit:
        raise InputError(label + " exceeds UTF-8 byte limit")


def _kind(value):
    if value is None:
        return "null"
    if type(value) is bool:
        return "boolean"
    if type(value) is int:
        if abs(value) > MAX_INTEGER:
            raise InputError("integer exceeds portable exact range")
        return "integer"
    if type(value) is float:
        if not math.isfinite(value):
            raise InputError("number must be finite")
        return "real"
    if type(value) is str:
        _bounded_text(value, MAX_TEXT_BYTES, "text value")
        return "string"
    raise InputError("record values must be JSON scalars; nested values unsupported")


def _scan(rows, all_fields):
    if type(rows) is not list:
        raise InputError("each snapshot must be a JSON array")
    if len(rows) > MAX_RECORDS:
        raise InputError("snapshot exceeds record limit")
    counts = {}
    for row in rows:
        if type(row) is not dict:
            raise InputError("each record must be a JSON object")
        if len(row) > MAX_FIELDS:
            raise InputError("record exceeds field limit")
        for field, value in row.items():
            _bounded_text(field, MAX_KEY_BYTES, "field name")
            all_fields.add(field)
            if len(all_fields) > MAX_FIELDS:
                raise InputError("combined snapshot exceeds distinct field limit")
            if field not in counts:
                counts[field] = Counter()
            counts[field][_kind(value)] += 1
    return counts


def _snapshot(counts, rows):
    present = sum(counts.values())
    return {
        "present": present,
        "absent": rows - present,
        "null": counts.get("null", 0),
        "types": {k: counts[k] for k in sorted(counts) if k != "null"},
        "required_observed": present == rows if rows else None,
    }


def _change(before_n, before_total, after_n, after_total):
    if not before_total or not after_total:
        return EMPTY
    delta = after_n * before_total - before_n * after_total
    return "increased" if delta > 0 else "decreased" if delta < 0 else "unchanged"


def compare(before, after):
    """Compare observed scalar record shapes without aligning rows or echoing values."""
    fields = set()
    b = _scan(before, fields)
    a = _scan(after, fields)
    bn, an = len(before), len(after)
    comparable = bool(bn and an)
    result = []
    for field in sorted(fields):
        left = _snapshot(b.get(field, {}), bn)
        right = _snapshot(a.get(field, {}), an)
        bt, at = set(left["types"]), set(right["types"])
        if not comparable:
            presence = EMPTY
        elif not left["present"]:
            presence = "introduced"
        elif not right["present"]:
            presence = "removed"
        else:
            presence = "observed_on_both_sides"
        result.append({
            "field": field,
            "before": left,
            "after": right,
            "presence_change": presence,
            "types_added": sorted(at - bt) if comparable else [],
            "types_removed": sorted(bt - at) if comparable else [],
            "absent_rate_change": _change(left["absent"], bn, right["absent"], an),
            "null_rate_change": _change(left["null"], bn, right["null"], an),
        })
    return {
        "schema": "pocket.lattice.l01.observed_schema_drift.v1",
        "observation_only": True,
        "rows_before": bn,
        "rows_after": an,
        "comparison_available": comparable,
        "fields": result,
    }


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError("duplicate JSON object key")
        result[key] = value
    return result


def _integer(token):
    if len(token) > 17:
        raise InputError("integer exceeds portable exact range")
    value = int(token)
    if abs(value) > MAX_INTEGER:
        raise InputError("integer exceeds portable exact range")
    return value


def _real(token):
    value = float(token)
    if not math.isfinite(value):
        raise InputError("number must be finite")
    return value


def _constant(_):
    raise InputError("number must be finite JSON")


def decode(raw):
    """Parse the exact stdin transport, rejecting duplicate keys and nonfinite values."""
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise InputError("input exceeds byte limit or is not bytes")
    try:
        data = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_object,
                          parse_int=_integer, parse_float=_real, parse_constant=_constant)
    except InputError:
        raise
    except (ValueError, UnicodeError, RecursionError, OverflowError):
        raise InputError("invalid JSON input") from None
    if type(data) is not dict or set(data) != {"before", "after"}:
        raise InputError("input must contain exactly before and after snapshots")
    return data["before"], data["after"]


def main():
    try:
        before, after = decode(sys.stdin.buffer.read(MAX_BYTES + 1))
        report = compare(before, after)
        print(json.dumps(report, sort_keys=True, ensure_ascii=True, allow_nan=False))
    except InputError as exc:
        print("L01 input error: " + str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
