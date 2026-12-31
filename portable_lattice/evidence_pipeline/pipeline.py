"""E01: fixed, bounded, offline source-integrity and temporal evidence pipeline."""
import hashlib
import json
import math
import sys

from portable_lattice.l01.schema_drift import compare as compare_schema
from portable_lattice.l02.multiset_delta import compare as compare_multiset
from portable_lattice.l04.bitemporal import retrieve
from portable_lattice.l16.quarantine import quarantine

MAX_BYTES = 2_097_152
MAX_INTEGER = (1 << 53) - 1
FIELDS = frozenset(("before_jsonl", "after_jsonl", "revisions",
                    "effective_at", "known_at", "key_fields"))
ERROR = b'{"error":{"code":"INVALID_INPUT","message":"Expected a valid bounded E01 evidence request."}}\n'


def _stable(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode("ascii")


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _receipt(input_bytes, input_format, result):
    return {"input_sha256": _digest(input_bytes), "input_format": input_format,
            "result_sha256": _digest(_stable(result)), "result": result}


def _object(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("duplicate object key")
        obj[k] = v
    return obj


def _integer(token):
    if len(token) > 17:
        raise ValueError("integer outside portable range")
    parsed = int(token)
    if abs(parsed) > MAX_INTEGER:
        raise ValueError("integer outside portable range")
    return parsed


def _real(token):
    if len(token) > 512:
        raise ValueError("numeric token exceeds limit")
    parsed = float(token)
    if not math.isfinite(parsed):
        raise ValueError("nonfinite number")
    return parsed


def _constant(_):
    raise ValueError("non-JSON numeric constant")


def _decode(raw):
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise ValueError("invalid envelope size")
    obj = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_object,
                     parse_int=_integer, parse_float=_real, parse_constant=_constant)
    if type(obj) is not dict or obj.keys() != FIELDS:
        raise ValueError("invalid envelope fields")
    if any(type(obj[k]) is not str for k in ("before_jsonl", "after_jsonl")):
        raise ValueError("UTF-8 JSONL strings required")
    return obj


def _quarantine(text):
    source = text.encode("utf-8", "strict")
    report = quarantine(source)
    counts = report["counts"]
    if counts["lines"] != counts["accepted"] + counts["rejected"]:
        raise RuntimeError("L16 count invariant failed")
    result = {
        "counts": counts,
        "accepted_line_hashes": [{k: row[k] for k in ("line", "sha256")}
                                 for row in report["accepted"]],
        "rejected": report["rejected"],
        "line_count_conserved": True,
    }
    return [row["record"] for row in report["accepted"]], _receipt(source, "utf8_jsonl", result)


def _comparison(before, after, keys):
    schema = compare_schema(before, after)
    delta = compare_multiset(before, after, keys)
    if (delta["unchanged_rows"] + delta["removed_rows"] != len(before)
            or delta["unchanged_rows"] + delta["added_rows"] != len(after)
            or (schema["rows_before"], schema["rows_after"]) != (len(before), len(after))):
        raise RuntimeError("L01/L02 count invariant failed")
    delta["row_counts_conserved"] = True
    pair = {"before": before, "after": after}
    return {"schema": _receipt(_stable(pair), "e01_canonical_json", schema),
            "delta": _receipt(_stable({**pair, "key_fields": keys}), "e01_canonical_json", delta)}


def _history(request):
    cause = {k: request[k] for k in ("revisions", "effective_at", "known_at")}
    picked = retrieve(**cause)
    counts = picked["counts"]
    excluded = {k: [] for k in ("effective", "recorded", "both")}
    for row in cause["revisions"]:
        e = row["effective_at"] > cause["effective_at"]
        k = row["recorded_at"] > cause["known_at"]
        if e or k:
            excluded["both" if e and k else "effective" if e else "recorded"].append(row["revision_id"])
    for ids in excluded.values():
        ids.sort()
    if (sum(map(len, excluded.values())) != counts["excluded"]
            or any(len(v) != counts["excluded_" + k] for k, v in excluded.items())
            or counts["input"] != counts["selected"] + counts["superseded"]
                                  + counts["excluded"] + counts["rejected"]):
        raise RuntimeError("L04 revision-count invariant failed")
    rows = [r["payload"] for r in picked["selected"]]
    result = {
        "effective_at": picked["effective_at"],
        "known_at": picked["known_at"],
        "counts": counts,
        "selected_revision_ids": [r["revision_id"] for r in picked["selected"]],
        "excluded_revision_ids": excluded,
        "projected_payload_sha256": _digest(_stable(rows)),
        "revision_count_conserved": True,
        "comparison_scope": "as_of_payloads_to_observed_after",
    }
    return rows, _receipt(_stable(cause), "e01_canonical_json", result)


def run(raw):
    request = _decode(raw)
    b, qb = _quarantine(request["before_jsonl"])
    a, qa = _quarantine(request["after_jsonl"])
    past, selection = _history(request)
    keys = request["key_fields"]
    coverage = ("partial_source_rows" if qb["result"]["counts"]["rejected"] or qa["result"]["counts"]["rejected"]
                else "no_rows" if not b and not a else "supplied_rows_only")
    return {
        "schema": "pocket.lattice.e01.data_evidence_pipeline.v1",
        "envelope_sha256": _digest(raw),
        "coverage": coverage,
        "external_completeness_verified": False,
        "quarantine": {"before": qb, "after": qa},
        "observed": _comparison(b, a, keys),
        "historical": {"selection": selection, **_comparison(past, a, keys)},
    }


def main():
    try:
        report = run(sys.stdin.buffer.read(MAX_BYTES + 1))
        payload = _stable(report)
    except (ValueError, OverflowError, RecursionError):
        sys.stderr.buffer.write(ERROR)
        return 2
    sys.stdout.buffer.write(payload + b"\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
