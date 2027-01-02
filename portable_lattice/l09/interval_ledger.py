"""L09: bounded offline half-open interval conflict and conservation ledger."""
import json
import sys

MIN_ENDPOINT = -(1 << 31)
MAX_ENDPOINT = (1 << 31) - 1
MAX_INTERVALS = 2_000
MAX_BYTES = 1_048_576
MAX_ID_BYTES = 128
MAX_WITNESS_IDS = 8
ERROR = '{"error":{"code":"INVALID_INPUT","message":"Expected a bounded interval ledger request."}}'


def _endpoint(value):
    if type(value) is not int or not MIN_ENDPOINT <= value <= MAX_ENDPOINT:
        raise ValueError("invalid signed bounded integer endpoint")
    return value


def _id(value):
    if (type(value) is not str or not value.strip() or len(value) > MAX_ID_BYTES
            or len(value.encode("utf-8", "strict")) > MAX_ID_BYTES):
        raise ValueError("invalid interval identifier")
    return value


def analyze(window, intervals):
    """Return exact durations and bounded active set witnesses within explicit window."""
    if type(window) is not list or len(window) != 2:
        raise ValueError("expected two-element window")
    lo, hi = map(_endpoint, window)
    if hi < lo:
        raise ValueError("inverted window")
    if type(intervals) is not list or len(intervals) > MAX_INTERVALS:
        raise ValueError("expected bounded interval list")
    counts = dict(input=len(intervals), fully_inside=0, clipped=0, outside=0, zero_length=0)
    events = {lo: ([], []), hi: ([], [])}
    seen, accounting = set(), []
    total_raw = total_inside = total_outside = 0
    for row in intervals:
        if type(row) is not dict or row.keys() != {"id", "start", "end"}:
            raise ValueError("invalid interval envelope")
        label = _id(row["id"])
        if label in seen:
            raise ValueError("duplicate interval identifier")
        seen.add(label)
        start, end = _endpoint(row["start"]), _endpoint(row["end"])
        if end < start:
            raise ValueError("inverted interval")
        a, b = max(start, lo), min(end, hi)
        original = end - start
        inside = max(0, b - a)
        if original == 0:
            status = "zero_length"
        elif inside == 0:
            status = "outside"
        elif inside == original:
            status = "fully_inside"
        else:
            status = "clipped"
        counts[status] += 1
        if inside:
            events.setdefault(a, ([], []))[0].append(label)
            events.setdefault(b, ([], []))[1].append(label)
        total_raw += original
        total_inside += inside
        total_outside += original - inside
        accounting.append({"id": label, "status": status,
                           "input_duration": original, "inside_duration": inside,
                           "outside_duration": original - inside,
                           "inside": [a,b] if inside else None})
    accounting.sort(key=lambda r: r["id"])
    active = set()
    positions = sorted(events)
    segments = []
    duration_by_count = {}
    peak = 0
    for i, t in enumerate(positions):
        starts, ends = events[t]
        # Remove endings first; touching endpoints never overlap.
        active.difference_update(ends)
        active.update(starts)
        if i + 1 == len(positions):
            break
        next_t = positions[i + 1]
        d = next_t - t
        n = len(active)
        peak = max(peak, n)
        ids = sorted(active)[:MAX_WITNESS_IDS]
        segments.append({"start": t, "end": next_t, "count": n,
                         "kind": "gap" if n == 0 else "covered" if n == 1 else "overlap",
                         "active_ids": ids, "omitted_active_ids": n - len(ids)})
        duration_by_count[n] = duration_by_count.get(n, 0) + d
    gap = duration_by_count.get(0, 0)
    union = sum(d for n, d in duration_by_count.items() if n > 0)
    double = sum(d for n, d in duration_by_count.items() if n >= 2)
    multi = sum(n*d for n, d in duration_by_count.items())
    conservation = {
        "window_partition": gap + union == hi-lo,
        "interval_partition": total_inside + total_outside == total_raw
                              and sum(counts[k] for k in counts if k != "input") == counts["input"],
        "multiplicity": multi == total_inside and not active
                        and sum(d for _, d in duration_by_count.items()) == hi-lo,
    }
    if not all(conservation.values()):
        raise RuntimeError("internal conservation invariant failed")
    return {
        "schema": "pocket.lattice.l09.interval_conflict_ledger.v1",
        "window": [lo, hi],
        "scope": "supplied_intervals_only",
        "counts": counts,
        "durations": {"window": hi-lo, "gap": gap, "union": union,
                      "double_covered": double, "multiplicity": multi,
                      "excess_multiplicity": multi-union},
        "input_duration_accounting": {"raw": total_raw, "inside": total_inside,
                                      "outside": total_outside},
        "peak_concurrency": peak,
        "duration_by_concurrency": [{"count": n, "duration": d} for n,d in sorted(duration_by_count.items())],
        "segments": segments, "intervals": accounting, "conservation": conservation,
    }


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate object key")
        result[key] = value
    return result


def _integer(token):
    if len(token) > 11:
        raise ValueError("oversize integer")
    return _endpoint(int(token))


def _reject(_):
    raise ValueError("noninteger JSON number")


def decode(raw):
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise ValueError("invalid envelope size")
    result = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_object,
                        parse_int=_integer, parse_float=_reject, parse_constant=_reject)
    if type(result) is not dict or result.keys() != {"window", "intervals"}:
        raise ValueError("invalid request envelope")
    return result


def main():
    try:
        report = analyze(**decode(sys.stdin.buffer.read(MAX_BYTES+1)))
        output = json.dumps(report, ensure_ascii=True, sort_keys=True,
                            allow_nan=False, separators=(",", ":"))
    except (ValueError, OverflowError, RecursionError):
        print(ERROR, file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
