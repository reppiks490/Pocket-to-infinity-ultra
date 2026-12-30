"""Small-record ETL algorithms. Indices are zero based. Times are integers in caller units."""
from bisect import bisect_left
from collections import Counter, defaultdict, deque
from itertools import combinations
from statistics import median

from lab_core import require, tool


def _aligned(*series):
    require(series[0] and all(len(s) == len(series[0]) for s in series), "Use nonempty equal-length arrays")


def _group(ids, times):
    _aligned(ids, times)
    out = defaultdict(list)
    for i, key in enumerate(ids):
        require(key and len(key) <= 100, "Use nonempty identifiers up to 100 characters")
        out[key].append(i)
    for idx in out.values():
        idx.sort(key=lambda i: times[i])
    return out


def _strict(times):
    require(times and all(a < b for a, b in zip(times, times[1:])), "Use strictly increasing times")


def _number(v):
    return type(v) in (int, float)


@tool("pipeline.densify", "Insert absent ticks on an integer time grid with observed row lineage",
      {"times": [1, 5], "values": [3, 8], "step": 2},
      {"times": [1, 3, 5], "indices": [0, None, 1], "values": [3, None, 8]})
def densify(times: list[int], values: list, step: int) -> dict:
    _aligned(times, values)
    _strict(times)
    require(step > 0 and (times[-1]-times[0])//step < 512 and all((t-times[0]) % step == 0 for t in times),
            "Use aligned ticks covering up to 512 steps")
    grid = list(range(times[0], times[-1]+1, step))
    observed = {t: i for i, t in enumerate(times)}
    indices = [observed.get(t) for t in grid]
    return {"times": grid, "indices": indices, "values": [values[i] if i is not None else None for i in indices]}


@tool("pipeline.bridge_nulls", "Interpolate internal missing values across numeric time spans no longer than max_span",
      {"times": [0, 1, 3, 4], "values": [3, None, 9, None], "max_span": 3},
      {"values": [3, 5, 9, None], "filled": [1]})
def bridge_nulls(times: list[int], values: list, max_span: int) -> dict:
    _aligned(times, values)
    _strict(times)
    require(max_span > 0 and all(x is None or _number(x) for x in values), "Use positive span and nullable numbers")
    observed = [i for i, x in enumerate(values) if x is not None]
    out, filled = values[:], []
    for a, b in zip(observed, observed[1:]):
        span = times[b]-times[a]
        if span <= max_span:
            for j in range(a+1, b):
                out[j] = values[a]+(values[b]-values[a])*(times[j]-times[a])/span
                filled.append(j)
    return {"values": out, "filled": filled}


@tool("pipeline.tumbling_windows", "Aggregate time events into fixed half-open windows aligned to an origin",
      {"times": [4, -2, 3], "values": [1, 3, 5], "width": 4},
      {"windows": [[-4, 0, 1, 3], [0, 4, 1, 5], [4, 8, 1, 1]]})
def tumbling_windows(times: list[int], values: list[float], width: int, origin: int = 0) -> dict:
    _aligned(times, values)
    require(width > 0, "Use a positive width")
    buckets = defaultdict(list)
    for t, v in zip(times, values):
        buckets[origin+((t-origin)//width)*width].append(v)
    return {"columns": ["start", "end", "count", "sum"],
            "windows": [[a, a+width, len(v), sum(v)] for a, v in sorted(buckets.items())]}


@tool("pipeline.watermark", "Simulate event-time watermarking and quarantine arrivals strictly behind the prior watermark",
      {"times": [10, 20, 14, 15, 30], "lateness": 5}, {"late": [2], "watermarks": [5, 15, 15, 15, 25]})
def watermark(times: list[int], lateness: int) -> dict:
    require(times and lateness >= 0, "Supply event times and nonnegative allowed lateness")
    high = times[0]
    marks, late = [], []
    for i, t in enumerate(times):
        if t < high-lateness:
            late.append(i)
        high = max(high, t)
        marks.append(high-lateness)
    return {"watermarks": marks, "late": late, "accepted": len(times)-len(late)}


@tool("pipeline.history", "Build type 2 slowly changing dimension validity intervals for string states",
      {"ids": ["u", "u", "u"], "times": [9, 1, 4], "states": ["B", "A", "A"]},
      {"versions": [["u", "A", 1, 9], ["u", "B", 9, None]]})
def history(ids: list[str], times: list[int], states: list[str]) -> dict:
    _aligned(times, states)
    versions = []
    for key, idx in _group(ids, times).items():
        _strict([times[i] for i in idx])
        starts = [idx[0]]+[i for i, j in zip(idx[1:], idx) if states[i] != states[j]]
        for i, j in zip(starts, starts[1:]+[None]):
            versions.append([key, states[i], times[i], times[j] if j is not None else None])
    return {"columns": ["id", "state", "from", "until"], "versions": versions}


@tool("pipeline.funnel", "Count users reaching successive event stages in order, allowing unrelated actions between stages",
      {"ids": ["a", "b", "a", "b"], "times": [1, 2, 3, 1],
       "events": ["visit", "visit", "buy", "buy"], "steps": ["visit", "buy"]}, {"counts": [2, 1]})
def funnel(ids: list[str], times: list[int], events: list[str], steps: list[str]) -> dict:
    _aligned(times, events)
    require(steps and all(steps), "Use nonempty funnel stages")
    counts = [0]*len(steps)
    traces = {}
    for key, idx in _group(ids, times).items():
        trace = []
        for i in idx:
            if events[i] == steps[len(trace)]:
                counts[len(trace)] += 1
                trace.append(i)
                if len(trace) == len(steps):
                    break
        traces[key] = trace
    return {"counts": counts, "stageIndices": traces}


@tool("pipeline.retention", "Cohort retention by first active period with unobserved future cells marked null",
      {"ids": ["a", "a", "b", "c"], "periods": [1, 2, 1, 2], "horizon": 2},
      {"cohorts": [1, 2], "rates": [[1, .5, None], [1, None, None]]})
def retention(ids: list[str], periods: list[int], horizon: int) -> dict:
    require(0 <= horizon <= 64, "Use horizon 0 to 64")
    groups = defaultdict(Counter)
    for idx in _group(ids, periods).values():
        start = periods[idx[0]]
        groups[start].update({periods[i]-start for i in idx})
    cohorts = sorted(groups)
    require(len(cohorts)*(horizon+1) <= 4000, "Cohort matrix exceeds 4000 cells")
    end = max(periods)
    rates = [[groups[c][j]/groups[c][0] if c+j <= end else None for j in range(horizon+1)] for c in cohorts]
    return {"cohorts": cohorts, "size": [groups[c][0] for c in cohorts], "rates": rates}


@tool("pipeline.event_pairs", "Match open and close events in FIFO order per identifier and report durations and orphans",
      {"ids": ["q", "q", "q"], "times": [5, 2, 3], "opened": [False, True, True]},
      {"pairs": [[1, 0, 3]], "unclosed": [2]})
def event_pairs(ids: list[str], times: list[int], opened: list) -> dict:
    _aligned(times, opened)
    require(all(type(x) is bool for x in opened), "Supply true for open and false for close")
    pairs, unclosed, unmatched = [], [], []
    for idx in _group(ids, times).values():
        queue = deque()
        for i in idx:
            if opened[i]:
                queue.append(i)
            elif queue:
                j = queue.popleft()
                pairs.append([j, i, times[i]-times[j]])
            else:
                unmatched.append(i)
        unclosed.extend(queue)
    return {"pairs": pairs, "unclosed": sorted(unclosed), "unmatched": sorted(unmatched)}


@tool("pipeline.concurrency", "Sweep interval endpoints for occupancy profile, total occupied time and peak simultaneous work",
      {"starts": [1, 2, 4], "ends": [3, 4, 8]}, {"peak": 2, "occupied": 7, "peakDuration": 1})
def concurrency(starts: list[int], ends: list[int]) -> dict:
    _aligned(starts, ends)
    require(all(a < b for a, b in zip(starts, ends)), "All intervals require start < end")
    changes = Counter(starts)
    changes.subtract(ends)
    ticks = sorted(t for t, n in changes.items() if n)
    require(len(ticks) <= 513, "Too many occupancy changes")
    active, profile, durations = 0, [], Counter()
    for a, b in zip(ticks, ticks[1:]):
        active += changes[a]
        durations[active] += b-a
        profile.append([a, b, active])
    peak = max(durations)
    return {"profile": profile, "occupied": sum(durations.values())-durations[0],
            "peak": peak, "peakDuration": durations[peak]}


@tool("pipeline.counter_rates", "Convert cumulative meter readings to rates assuming resets to zero on decreases",
      {"times": [0, 2, 5], "readings": [1, 5, 3]}, {"rates": [2, 1], "resetAt": [2]})
def counter_rates(times: list[int], readings: list[float]) -> dict:
    _aligned(times, readings)
    _strict(times)
    require(len(times) >= 2 and min(readings) >= 0, "Use two or more nonnegative readings")
    increments = [b-a if b >= a else b for a, b in zip(readings, readings[1:])]
    return {"increments": increments, "resetAt": [i for i, x in enumerate(readings[1:], 1) if x < readings[i-1]],
            "rates": [x/(b-a) for x, a, b in zip(increments, times, times[1:])]}


@tool("pipeline.time_weighted", "Integrate last-observation-held numeric values over a fully covered time range",
      {"times": [0, 2, 6], "values": [1, 5, 3], "start": 1, "end": 5},
      {"mean": 4, "integral": 16})
def time_weighted(times: list[int], values: list[float], start: int, end: int) -> dict:
    _aligned(times, values)
    _strict(times)
    require(times[0] <= start < end <= times[-1], "Use a covered start and end")
    weights = [max(0, min(end, b)-max(start, a)) for a, b in zip(times, times[1:])]+[0]
    total = sum(v*w for v, w in zip(values, weights))
    return {"duration": weights, "integral": total, "mean": total/(end-start)}


@tool("pipeline.nearest_join", "Match each target to the closest sample within tolerance, breaking ties toward earlier time",
      {"targets": [1, 5, 9], "samples": [6, 4], "tolerance": 2}, {"indices": [None, 1, None]})
def nearest_join(targets: list[int], samples: list[int], tolerance: int) -> dict:
    require(samples and len(set(samples)) == len(samples) and tolerance >= 0,
            "Use unique sample times and nonnegative tolerance")
    origin = {x: i for i, x in enumerate(samples)}
    ordered = sorted(samples)
    idx, delta = [], []
    for t in targets:
        pos = bisect_left(ordered, t)
        best = min(ordered[max(0, pos-1):pos+1], key=lambda x: abs(x-t))
        accepted = abs(best-t) <= tolerance
        idx.append(origin[best] if accepted else None)
        delta.append(best-t if accepted else None)
    return {"indices": idx, "offsets": delta}


@tool("pipeline.occurrence_join", "Pair repeated keys by occurrence order without a Cartesian product",
      {"left": ["a", "a", "b"], "right": ["b", "a", "c"]},
      {"pairs": [[0, 1], [2, 0]], "leftOnly": [1], "rightOnly": [2]})
def occurrence_join(left: list[str], right: list[str]) -> dict:
    slots = defaultdict(deque)
    for i, key in enumerate(right):
        slots[key].append(i)
    pairs, left_only = [], []
    for i, key in enumerate(left):
        if slots[key]:
            pairs.append([i, slots[key].popleft()])
        else:
            left_only.append(i)
    return {"pairs": pairs, "leftOnly": left_only, "rightOnly": sorted(i for q in slots.values() for i in q)}


@tool("pipeline.dictionary_encode", "Encode categorical strings as first-seen integer codes while preserving nulls",
      {"values": ["west", "east", None, "west"]}, {"labels": ["west", "east"], "codes": [0, 1, None, 0]})
def dictionary_encode(values: list) -> dict:
    require(all(type(v) is str or v is None for v in values), "Use strings or null")
    labels = {}
    codes = [None if x is None else labels.setdefault(x, len(labels)) for x in values]
    return {"labels": list(labels), "codes": codes}


@tool("pipeline.multi_hot", "Expand sets of labels to a binary feature matrix with sorted columns",
      {"sets": [["z", "a"], ["a"], []]}, {"columns": ["a", "z"], "matrix": [[1, 1], [1, 0], [0, 0]]})
def multi_hot(sets: list) -> dict:
    require(all(type(row) is list and all(type(x) is str for x in row) for row in sets),
            "Use one string array per record")
    labels = sorted({x for row in sets for x in row})
    require(len(labels) <= 512 and len(labels)*len(sets) <= 12000, "Feature matrix exceeds limits")
    return {"columns": labels, "matrix": [[int(x in row) for x in labels] for row in map(set, sets)]}


@tool("pipeline.run_length", "Compress consecutive string values into runs with starts and lengths",
      {"values": ["a", "a", "b", "a"]}, {"runs": [["a", 0, 2], ["b", 2, 1], ["a", 3, 1]]})
def run_length(values: list[str]) -> dict:
    runs = []
    for i, value in enumerate(values):
        if not runs or runs[-1][0] != value:
            runs.append([value, i, 1])
        else:
            runs[-1][2] += 1
    return {"runs": runs, "savedEntries": len(values)-len(runs)}


@tool("pipeline.impute_by_group", "Replace null observations by group median with global median fallback",
      {"groups": ["a", "a", "b", "c"], "values": [None, 4, None, 6]},
      {"values": [4, 4, 5, 6], "globalFallback": [2]})
def impute_by_group(groups: list[str], values: list) -> dict:
    _aligned(groups, values)
    require(all(x is None or _number(x) for x in values), "Use numbers or null")
    by_group = defaultdict(list)
    for key, x in zip(groups, values):
        if x is not None:
            by_group[key].append(x)
    require(by_group, "Supply observed values")
    typical = {g: median(v) for g, v in by_group.items()}
    fallback = median([x for x in values if x is not None])
    return {"values": [typical.get(key, fallback) if x is None else x for key, x in zip(groups, values)],
            "globalFallback": [i for i, key in enumerate(groups) if key not in typical]}


@tool("pipeline.target_encode", "Ordered categorical target mean encoding using earlier rows and a supplied smoothing prior",
      {"labels": ["x", "y", "x"], "targets": [5, 6, 7], "prior": 3}, {"encoded": [3, 3, 4]})
def target_encode(labels: list[str], targets: list[float], prior: float, weight: float = 1) -> dict:
    _aligned(labels, targets)
    require(weight >= 1e-9, "Prior weight should be at least 1e-9")
    total, count, encoded = Counter(), Counter(), []
    for key, t in zip(labels, targets):
        encoded.append((total[key]+weight*prior)/(count[key]+weight))
        total[key] += t
        count[key] += 1
    return {"encoded": encoded}


@tool("pipeline.stratify", "Assign equal-size cross-validation folds by round-robin across sorted class groups",
      {"labels": ["b", "a", "a", "b", "a"], "folds": 2}, {"assignment": [1, 0, 1, 0, 0]})
def stratify(labels: list[str], folds: int) -> dict:
    require(2 <= folds <= len(labels), "Use at least two folds and at least one row per fold")
    assignment = [0]*len(labels)
    indices = [[] for _ in range(folds)]
    for j, i in enumerate(sorted(range(len(labels)), key=lambda i: labels[i])):
        assignment[i] = j % folds
        indices[j % folds].append(i)
    return {"assignment": assignment, "indices": [sorted(idx) for idx in indices]}


@tool("pipeline.candidate_keys", "Find all minimal unique column sets over a complete scalar table using observed rows",
      {"rows": [{"a": 0, "b": 1, "c": "x"}, {"a": 0, "b": 2, "c": "y"}, {"a": 1, "b": 1, "c": "z"}]},
      {"keys": [["c"], ["a", "b"]]})
def candidate_keys(rows: list) -> dict:
    require(len(rows) >= 2 and type(rows[0]) is dict and 1 <= len(rows[0]) <= 10,
            "Use 2 or more rows of up to 10 columns")
    cols = sorted(rows[0])
    require(all(type(r) is dict and r.keys() == rows[0].keys() and
                all(type(x) in (int, float, bool, str) for x in r.values()) for r in rows),
            "Supply the same non-null scalar columns throughout")
    matrix = [[(type(r[c]) is bool, r[c]) for c in cols] for r in rows]
    keys = []
    for width in range(1, len(cols)+1):
        for combo in combinations(range(len(cols)), width):
            if any(k.issubset(combo) for k in keys):
                continue
            if len({tuple(row[i] for i in combo) for row in matrix}) == len(rows):
                keys.append(set(combo))
    return {"keys": [[cols[i] for i in sorted(k)] for k in keys]}


@tool("pipeline.category_rollup", "Compute hierarchical subtotals and grand total for each prefix of a category path",
      {"paths": [["east", "a"], ["east", "b"]], "values": [3, 2]},
      {"totals": [[[], 5], [["east"], 5], [["east", "a"], 3], [["east", "b"], 2]]})
def category_rollup(paths: list, values: list[float]) -> dict:
    _aligned(paths, values)
    totals = Counter()
    for path, v in zip(paths, values):
        require(type(path) is list and 1 <= len(path) <= 8 and all(type(x) is str and x for x in path),
                "Categories need 1 to 8 labels")
        for n in range(len(path)+1):
            totals[tuple(path[:n])] += v
    require(len(totals) <= 512, "Over 512 subtotals")
    return {"totals": [[list(k), totals[k]] for k in sorted(totals)]}


@tool("pipeline.reset_sum", "Accumulate values within each group with explicit row-level reset signals",
      {"groups": ["a", "b", "a", "a"], "values": [3, 1, 2, 4], "reset": [False, False, False, True]},
      {"running": [3, 1, 5, 4]})
def reset_sum(groups: list[str], values: list[float], reset: list) -> dict:
    _aligned(groups, values, reset)
    require(all(type(x) is bool for x in reset), "Use boolean reset indicators")
    total, out = Counter(), []
    for key, x, flag in zip(groups, values, reset):
        if flag:
            total[key] = 0
        total[key] += x
        out.append(total[key])
    return {"running": out, "final": dict(total)}


@tool("pipeline.drift", "Measure categorical distribution drift by population stability index with additive smoothing",
      {"baseline": ["a", "b"], "current": ["b", "a"]}, {"psi": 0, "categories": ["a", "b"]})
def drift(baseline: list[str], current: list[str], smoothing: float = .5) -> dict:
    from math import log
    require(baseline and current and smoothing >= 1e-9, "Supply nonempty samples and positive smoothing >= 1e-9")
    categories = sorted(set(baseline+current))
    require(len(categories) <= 512, "Use at most 512 categories")

    def distribution(values):
        counts = Counter(values)
        return [(counts[t]+smoothing)/(len(values)+smoothing*len(categories)) for t in categories]
    a, b = distribution(baseline), distribution(current)
    contributions = [(p-q)*log(p/q) for p, q in zip(a, b)]
    return {"categories": categories, "baseline": a, "current": b, "contribution": contributions,
            "psi": sum(contributions)}


@tool("pipeline.sequence_audit", "Audit integer sequence numbers for duplicate deliveries, reordering and absent ranges",
      {"numbers": [10, 14, 12, 12]}, {"duplicateIndices": [3], "outOfOrder": [2], "missing": [[11, 11], [13, 13]]})
def sequence_audit(numbers: list[int]) -> dict:
    require(numbers, "Supply sequence numbers")
    seen, high = set(), numbers[0]
    duplicates, unordered = [], []
    for i, x in enumerate(numbers):
        if x in seen:
            duplicates.append(i)
        elif x < high:
            unordered.append(i)
        seen.add(x)
        high = max(high, x)
    order = sorted(seen)
    missing = [[a+1, b-1] for a, b in zip(order, order[1:]) if b > a+1]
    return {"duplicateIndices": duplicates, "outOfOrder": unordered, "missing": missing,
            "missingCount": high-order[0]+1-len(order)}
