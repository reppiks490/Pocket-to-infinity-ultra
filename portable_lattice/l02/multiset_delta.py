"""Lattice L02: exact typed keyed multiset reconciliation for JSON records."""
import json
import math
import sys
from collections import Counter

MAX_BYTES = 1_048_576
MAX_RECORDS = 1_000
MAX_FIELDS = 128
MAX_KEY_FIELDS = 8
MAX_KEY_BYTES = 128
MAX_TEXT_BYTES = 4_096
MAX_INTEGER = (1 << 53) - 1

class InputError(ValueError):
    """A bounded static input failure; does not echo record contents."""


def _bounded_text(value, limit, label):
    if type(value) is not str:
        raise InputError(label + " must be text")
    if len(value) > limit:
        raise InputError(label + " exceeds UTF-8 byte limit")
    try:
        length = len(value.encode("utf-8", "strict"))
    except UnicodeError:
        raise InputError(label + " contains invalid Unicode") from None
    if length > limit:
        raise InputError(label + " exceeds UTF-8 byte limit")


def _validate_scalar(value):
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        if abs(value) > MAX_INTEGER:
            raise InputError("integer exceeds portable exact range")
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise InputError("number must be finite")
        return
    if type(value) is str:
        _bounded_text(value, MAX_TEXT_BYTES, "text value")
        return
    raise InputError("nested or non-JSON scalar record value")


def _canonical(value):
    # JSON distinguishes true/1/1.0/"1"; its escaping avoids delimiter collisions.
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False)


def _validate_keys(key_fields):
    if type(key_fields) is not list or not 1 <= len(key_fields) <= MAX_KEY_FIELDS:
        raise InputError("key_fields must contain 1 to 8 field names")
    for key in key_fields:
        _bounded_text(key, MAX_KEY_BYTES, "key field")
    if len(set(key_fields)) != len(key_fields):
        raise InputError("key_fields must be unique")


def _index(rows, key_fields, fields, byte_budget):
    if type(rows) is not list:
        raise InputError("each snapshot must be an array")
    if len(rows) > MAX_RECORDS:
        raise InputError("snapshot exceeds record limit")
    groups = {}
    for row in rows:
        if type(row) is not dict:
            raise InputError("each record must be an object")
        if len(row) > MAX_FIELDS:
            raise InputError("record exceeds field limit")
        for field, value in row.items():
            _bounded_text(field, MAX_KEY_BYTES, "field name")
            fields.add(field)
            if len(fields) > MAX_FIELDS:
                raise InputError("combined snapshots exceed field limit")
            _validate_scalar(value)
        if any(key not in row or row[key] is None for key in key_fields):
            raise InputError("key field is missing or null")
        row_token = _canonical(row)
        byte_budget -= len(row_token.encode("utf-8"))
        if byte_budget < 0:
            raise InputError("combined canonical row bytes exceed limit")
        key_token = _canonical([row[key] for key in key_fields])
        groups.setdefault(key_token, Counter())[row_token] += 1
    return groups, byte_budget


def _residual(counter, matched):
    return [{"row": json.loads(token), "count": count - matched[token]}
            for token, count in sorted(counter.items()) if count > matched[token]]


def _changes(before, after):
    result = []
    for field in sorted(set(before) | set(after)):
        b, a = field in before, field in after
        if b and a and _canonical(before[field]) == _canonical(after[field]):
            continue
        row = {"field": field, "before_present": b, "after_present": a}
        if b:
            row["before_value"] = before[field]
        if a:
            row["after_value"] = after[field]
        result.append(row)
    return result


def compare(before, after, key_fields):
    """Return exact row-multiset delta grouped by ordered scalar keys.

    Only groups with exactly one row on both sides can yield field-level
    unique changes. Duplicate groups are never paired, even when their
    unmatched cardinalities later happen to equal one.
    """
    _validate_keys(key_fields)
    fields = set()
    b, remaining = _index(before, key_fields, fields, MAX_BYTES)
    a, _ = _index(after, key_fields, fields, remaining)
    groups = []
    unchanged_rows = removed_rows = added_rows = duplicate_groups = unique_changed = 0
    for key in sorted(set(b) | set(a)):
        left, right = b.get(key, Counter()), a.get(key, Counter())
        bn, an = sum(left.values()), sum(right.values())
        matched = left & right
        n = sum(matched.values())
        unchanged_rows += n
        removed_rows += bn - n
        added_rows += an - n
        before_residual, after_residual = _residual(left, matched), _residual(right, matched)
        duplicate = max(bn, an) > 1
        changes = []
        if duplicate:
            duplicate_groups += 1
            status = "duplicate_unchanged" if bn == an == n else "duplicate_delta"
        elif bn == 0:
            status = "added_key"
        elif an == 0:
            status = "removed_key"
        elif n == 1:
            status = "unique_unchanged"
        else:
            status = "unique_changed"
            unique_changed += 1
            changes = _changes(before_residual[0]["row"], after_residual[0]["row"])
        groups.append({"key": json.loads(key), "status": status,
                       "before_count": bn, "after_count": an, "unchanged_count": n,
                       "before_residual": before_residual, "after_residual": after_residual,
                       "changes": changes})
    return {"schema": "pocket.lattice.l02.keyed_multiset_delta.v1",
            "key_fields": list(key_fields), "rows_before": len(before), "rows_after": len(after),
            "unchanged_rows": unchanged_rows, "removed_rows": removed_rows,
            "added_rows": added_rows, "duplicate_key_groups": duplicate_groups,
            "unique_changed_groups": unique_changed, "groups": groups}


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
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise InputError("input exceeds byte limit or is not bytes")
    try:
        data = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_object,
                          parse_int=_integer, parse_float=_real, parse_constant=_constant)
    except InputError:
        raise
    except (ValueError, UnicodeError, RecursionError, OverflowError):
        raise InputError("invalid JSON input") from None
    if type(data) is not dict or set(data) != {"before", "after", "key_fields"}:
        raise InputError("input must contain exactly before, after, key_fields")
    return data["before"], data["after"], data["key_fields"]


def main():
    try:
        result = compare(*decode(sys.stdin.buffer.read(MAX_BYTES + 1)))
        print(json.dumps(result, sort_keys=True, ensure_ascii=True, allow_nan=False))
    except InputError as exc:
        print("L02 input error: " + str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
