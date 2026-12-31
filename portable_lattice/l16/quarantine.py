"""L16: deterministic, offline, exact-byte JSONL quarantine."""
from __future__ import annotations

import hashlib
import json
import math
import sys

MAX_INPUT_BYTES = 2 * 1024 * 1024
MAX_LINES = 10_000
MAX_LINE_BYTES = 64 * 1024
MAX_RECORD_BYTES = 32 * 1024
MAX_FIELDS = 128
MAX_NUMBER_CHARS = 512
MAX_NESTING = 64


class Rejected(ValueError):
    """Stable rejection reason, never contains any input text."""


def _object(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise Rejected("duplicate_key")
        row[key] = value
    return row


def _nonfinite(_):
    raise Rejected("nonfinite_number")


def _integer(token):
    if len(token.lstrip("-")) > MAX_NUMBER_CHARS:
        raise Rejected("number_too_long")
    return int(token)


def _float(token):
    if len(token) > MAX_NUMBER_CHARS:
        raise Rejected("number_too_long")
    value = float(token)
    if not math.isfinite(value):
        raise Rejected("nonfinite_number")
    return value


def _check_nesting(text):
    # Count syntax brackets only, never brackets inside escaped JSON strings.
    level = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "{[":
            level += 1
            if level > MAX_NESTING:
                raise Rejected("nesting_too_deep")
        elif char in "]}":
            level -= 1
            if level < 0:
                raise Rejected("invalid_json")


def _parse(line):
    if len(line) > MAX_LINE_BYTES:
        raise Rejected("line_too_long")
    if line.endswith(b"\n"):
        payload = line[:-2] if line.endswith(b"\r\n") else line[:-1]
    else:
        payload = line
    if len(payload) > MAX_RECORD_BYTES:
        raise Rejected("record_too_large")
    if not payload.strip(b" \t\r"):
        raise Rejected("blank_line")
    try:
        text = payload.decode("utf-8", "strict")
    except UnicodeDecodeError:
        raise Rejected("invalid_utf8") from None
    _check_nesting(text)
    try:
        record = json.loads(text, object_pairs_hook=_object, parse_constant=_nonfinite,
                            parse_int=_integer, parse_float=_float)
    except json.JSONDecodeError:
        raise Rejected("invalid_json") from None
    if type(record) is not dict:
        raise Rejected("not_object")
    if len(record) > MAX_FIELDS:
        raise Rejected("too_many_fields")
    for key, value in record.items():
        if type(value) not in (str, int, float, bool, type(None)):
            raise Rejected("non_scalar")
        try:
            key.encode("utf-8", "strict")
            if type(value) is str:
                value.encode("utf-8", "strict")
        except UnicodeEncodeError:
            raise Rejected("invalid_unicode") from None
    return record


def quarantine(raw: bytes) -> dict:
    """Classify physical LF-delimited lines, retaining hashes of exact source bytes."""
    if not isinstance(raw, bytes):
        raise TypeError("raw must be bytes")
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("input_too_large")
    lines = raw.count(b"\n") + int(bool(raw) and not raw.endswith(b"\n"))
    if lines > MAX_LINES:
        raise ValueError("too_many_lines")

    accepted, rejected = [], []
    start = 0
    for index in range(1, lines + 1):
        separator = raw.find(b"\n", start)
        end = len(raw) if separator == -1 else separator + 1
        line = raw[start:end]
        start = end
        item = {"line": index, "sha256": hashlib.sha256(line).hexdigest()}
        try:
            record = _parse(line)
        except Rejected as exc:
            rejected.append({**item, "reason": str(exc)})
        else:
            accepted.append({**item, "record": record})

    return {
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "counts": {"lines": lines, "accepted": len(accepted), "rejected": len(rejected)},
        "accepted": accepted,
        "rejected": rejected,
    }


def main() -> int:
    try:
        receipt = quarantine(sys.stdin.buffer.read(MAX_INPUT_BYTES + 1))
    except ValueError as exc:
        if str(exc) not in ("input_too_large", "too_many_lines"):
            raise
        receipt = {"error": str(exc)}
        status = 2
    else:
        status = 0
    print(json.dumps(receipt, sort_keys=True, ensure_ascii=True, allow_nan=False,
                     separators=(",", ":")))
    return status


if __name__ == "__main__":
    raise SystemExit(main())

