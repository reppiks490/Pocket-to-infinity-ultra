"""Offline CI and delivery analysis on supplied report text and historical measurements."""
from collections import Counter, defaultdict
from itertools import product
from math import ceil, isfinite, prod
from statistics import median
import re

from lab_core import require, tool
from lab_engineering_formats import _xml


def _aligned(*series):
    require(series[0] and all(len(x) == len(series[0]) for x in series), "Supply nonempty aligned arrays")


def _rate(n, d):
    return n/d if d else None


@tool("build.junit", "Summarize JUnit XML test cases by status, name and elapsed seconds from supplied suites",
      {"text": '<testsuite><testcase name="a" time="1.5"/><testcase name="b"><failure/></testcase></testsuite>'},
      {"counts": {"pass": 1, "failure": 1}, "seconds": 1.5, "failing": [1]})
def junit(text: str) -> dict:
    root = _xml(text)
    require(root.tag.rsplit("}", 1)[-1] in ("testsuites", "testsuite"), "Supply a JUnit suite or suites")
    cases, counts, failed = [], Counter(), []
    for case in root.iter():
        if case.tag.rsplit("}", 1)[-1] != "testcase":
            continue
        name, seconds = case.get("name"), float(case.get("time", 0))
        require(name and len(cases) < 512 and isfinite(seconds) and 0 <= seconds <= 1e9,
                "Use up to 512 named test cases with finite nonnegative times")
        tags = {node.tag.rsplit("}", 1)[-1] for node in case}
        status = next((k for k in ("error", "failure", "skipped") if k in tags), "pass")
        counts[status] += 1
        if status in ("error", "failure"):
            failed.append(len(cases))
        cases.append([case.get("classname", ""), name, status, seconds])
    return {"cases": cases, "counts": dict(counts), "seconds": sum(row[3] for row in cases), "failing": failed}


@tool("build.tap", "Check flat numbered TAP result plans, skip and TODO directives and unexpected failures",
      {"text": "TAP version 13\n1..3\nok 1\nnot ok 2 - bad\nnot ok 3 # TODO"},
      {"failed": [2], "todo": [3], "planMatches": True})
def tap(text: str) -> dict:
    plan, failed, todo, skipped, ids = None, [], [], [], []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#") or line.startswith("TAP version "):
            continue
        m = re.fullmatch(r"1\.\.([0-9]{1,6})(?:\s+#.*)?", line)
        if m:
            require(plan is None, "Repeated TAP plan")
            plan = int(m[1])
            continue
        result = re.fullmatch(r"(not ok|ok)\s+([0-9]{1,6})(?:\s+(.*))?", line)
        require(result and len(ids) < 512, "Use at most 512 flat numbered TAP test lines")
        n = int(result[2])
        ids.append(n)
        directive = re.search(r"#\s*(TODO|SKIP)\b", result[3] or "", re.I)
        if directive:
            (todo if directive[1].upper() == "TODO" else skipped).append(n)
        elif result[1] == "not ok":
            failed.append(n)
    require(plan is not None, "Missing TAP test plan")
    return {"failed": failed, "todo": todo, "skipped": skipped, "executed": len(ids),
            "planMatches": plan == len(ids) and ids == list(range(1, len(ids)+1))}


def _coverage(text):
    files = defaultdict(Counter)
    current = None
    for line in text.splitlines():
        if line.startswith("SF:"):
            current = line[3:]
            require(0 < len(current) <= 512, "Supply bounded LCOV source names")
            files[current]
        elif line.startswith("DA:"):
            m = re.fullmatch(r"DA:([0-9]{1,9}),([0-9]{1,12})(?:,[^,]*)?", line)
            require(current and m and int(m[1]) > 0, "Malformed LCOV line entry")
            files[current][int(m[1])] += int(m[2])
        elif line == "end_of_record":
            current = None
    require(files and len(files) <= 512, "Supply up to 512 LCOV source files")
    return files


@tool("build.lcov", "Aggregate LCOV DA line hits across repeated source records and report per-file coverage",
      {"text": "SF:a.py\nDA:1,2\nDA:2,0\nend_of_record"}, {"covered": 1, "lines": 2, "fraction": .5})
def lcov(text: str) -> dict:
    totals = [[key, len(lines), sum(n > 0 for n in lines.values())] for key, lines in _coverage(text).items()]
    count, covered = sum(r[1] for r in totals), sum(r[2] for r in totals)
    return {"columns": ["file", "lines", "covered"], "files": totals,
            "covered": covered, "lines": count, "fraction": _rate(covered, count)}


@tool("build.patch_coverage", "Check changed source lines against LCOV, separating uncovered executable lines from unreported ones",
      {"text": "SF:x\nDA:4,0\nDA:6,1\nend_of_record", "changed": {"x": [4, 5, 6]}},
      {"missed": {"x": [4]}, "unreported": {"x": [5]}, "fraction": .5})
def patch_coverage(text: str, changed: dict) -> dict:
    files = _coverage(text)
    missed, unknown = defaultdict(list), defaultdict(list)
    used = hit = 0
    for key, lines in changed.items():
        require(type(lines) is list and all(type(x) is int and x > 0 for x in lines) and len(set(lines)) == len(lines),
                "Use distinct positive line numbers per file")
        for n in lines:
            if n not in files.get(key, {}):
                unknown[key].append(n)
                continue
            used += 1
            if files[key][n]:
                hit += 1
            else:
                missed[key].append(n)
    return {"missed": dict(missed), "unreported": dict(unknown), "covered": hit,
            "reported": used, "fraction": _rate(hit, used)}


def _outcomes(values):
    require(type(values) is list and all(x in ("pass", "fail", "skip") for x in values),
            "Use pass, fail and skip test outcomes")
    return [x for x in values if x != "skip"]


@tool("build.flakiness", "Find inconsistent test histories and pass-fail switch rates excluding skipped runs",
      {"history": {"a": ["pass", "skip", "fail", "pass"], "b": ["fail"]}},
      {"mixed": ["a"], "switchRates": {"a": 1, "b": None}})
def flakiness(history: dict) -> dict:
    rates, mixed, failures = {}, [], {}
    for test, series in history.items():
        values = _outcomes(series)
        flips = sum(a != b for a, b in zip(values, values[1:]))
        rates[test] = _rate(flips, max(0, len(values)-1))
        failures[test] = _rate(values.count("fail"), len(values))
        if flips:
            mixed.append(test)
    return {"mixed": sorted(mixed), "switchRates": rates, "failureRates": failures}


@tool("build.test_delta", "Compare test snapshots for new failures, persistent failures, fixes, missing tests and new skips",
      {"before": {"a": "pass", "b": "fail", "c": "pass"}, "after": {"a": "fail", "b": "pass"}},
      {"failedNow": ["a"], "fixed": ["b"], "missing": ["c"]})
def test_delta(before: dict, after: dict) -> dict:
    _outcomes(list(before.values())+list(after.values()))
    return {"failedNow": sorted(k for k, v in after.items() if v == "fail" and before.get(k) != "fail"),
            "fixed": sorted(k for k, v in after.items() if v == "pass" and before.get(k) == "fail"),
            "persistent": sorted(k for k, v in after.items() if v == before.get(k) == "fail"),
            "skippedNow": sorted(k for k, v in after.items() if v == "skip" and before.get(k) != "skip"),
            "missing": sorted(before.keys()-after.keys()), "new": sorted(after.keys()-before.keys())}


@tool("build.retry_cost", "Measure seconds spent on test retries, failures recovered and unrecovered after final attempts",
      {"attempts": [[4, 2], [1], [3, 3, 2]], "passed": [True, True, False]},
      {"retrySeconds": 7, "recovered": [0], "failed": [2]})
def retry_cost(attempts: list[list[float]], passed: list) -> dict:
    _aligned(attempts, passed)
    require(all(row and min(row) >= 0 for row in attempts) and all(type(x) is bool for x in passed),
            "Supply nonnegative attempt durations and boolean final outcomes")
    retry = sum(sum(r[1:]) for r in attempts)
    total = sum(map(sum, attempts))
    return {"retrySeconds": retry, "totalSeconds": total, "retryShare": _rate(retry, total),
            "recovered": [i for i, ok in enumerate(passed) if ok and len(attempts[i]) > 1],
            "failed": [i for i, ok in enumerate(passed) if not ok]}


@tool("build.slowdowns", "Detect benchmark median regressions exceeding both absolute and relative duration thresholds",
      {"baseline": [[4, 5, 4], [1, 1]], "current": [[7, 6], [1, 1.2]], "absolute": 1, "relative": .2},
      {"regressed": [0]})
def slowdowns(baseline: list[list[float]], current: list[list[float]], absolute: float, relative: float) -> dict:
    _aligned(baseline, current)
    require(min(absolute, relative) >= 0 and all(row and min(row) > 0 for row in baseline+current),
            "Use positive durations and nonnegative thresholds")
    a, b = list(map(median, baseline)), list(map(median, current))
    deltas = [y-x for x, y in zip(a, b)]
    ratios = [d/x for d, x in zip(deltas, a)]
    return {"delta": deltas, "relative": ratios,
            "regressed": [i for i, d in enumerate(deltas) if d > absolute and ratios[i] > relative]}


@tool("build.test_impact", "Select tests touching changed files by measured test-to-file coverage and report untested files",
      {"changed": ["a", "c"], "touches": {"testA": ["a", "b"], "testB": ["b"]}},
      {"selected": ["testA"], "untested": ["c"]})
def test_impact(changed: list[str], touches: dict) -> dict:
    require(changed and all(changed), "Supply changed filenames")
    wanted, seen, selected = set(changed), set(), []
    for test, paths in sorted(touches.items()):
        require(type(paths) is list and all(type(x) is str and x for x in paths), "Use arrays of filenames")
        if wanted.intersection(paths):
            selected.append(test)
            seen.update(paths)
    return {"selected": selected, "untested": sorted(wanted-seen)}


@tool("build.ci_matrix", "Expand string-valued CI build axes with partial-match exclusions into deterministic job combinations",
      {"axes": {"os": ["linux", "mac"], "py": ["3.10", "3.11"]}, "exclude": [{"os": "mac", "py": "3.10"}]},
      {"count": 3, "excluded": 1})
def ci_matrix(axes: dict, exclude: list) -> dict:
    require(1 <= len(axes) <= 12 and all(0 < len(k) <= 48 for k in axes), "Supply up to 12 named axes")
    for options in axes.values():
        require(type(options) is list and options and all(type(x) is str and 0 < len(x) <= 80 for x in options)
                and len(set(options)) == len(options), "Use distinct string options up to 80 characters")
    total = prod(map(len, axes.values()))
    require(total <= 512, "Over 512 combinations")
    for rule in exclude:
        require(type(rule) is dict and rule and all(k in axes and v in axes[k] for k, v in rule.items()),
                "Each exclusion should specify valid axis options")
    jobs = []
    keys = sorted(axes)
    for item in product(*(axes[k] for k in keys)):
        job = dict(zip(keys, item))
        if not any(all(job[k] == v for k, v in rule.items()) for rule in exclude):
            jobs.append(job)
    return {"jobs": jobs, "count": len(jobs), "excluded": total-len(jobs)}


@tool("build.mutation_score", "Compute mutation testing score excluding equivalent and invalid mutants with survivors and no-coverage counts",
      {"statuses": ["killed", "survived", "equivalent", "uncovered", "invalid"]},
      {"score": 0.3333333333333333, "survivors": [1], "uncovered": [3]})
def mutation_score(statuses: list[str]) -> dict:
    require(statuses and set(statuses) <= {"killed", "survived", "uncovered", "equivalent", "invalid"},
            "Use killed, survived, uncovered, equivalent or invalid outcomes")
    freq = Counter(statuses)
    total = sum(freq[x] for x in ("killed", "survived", "uncovered"))
    return {"score": _rate(freq["killed"], total), "eligible": total, "counts": dict(freq),
            "survivors": [i for i, x in enumerate(statuses) if x == "survived"],
            "uncovered": [i for i, x in enumerate(statuses) if x == "uncovered"]}


@tool("build.bundle_budget", "Track per-file release bundle growth, removed assets, byte budgets and total headroom",
      {"before": {"main.js": 900, "old": 50}, "after": {"main.js": 1100}, "limits": {"main.js": 1000}, "budget": 1200},
      {"over": {"main.js": 100}, "headroom": 100, "growth": 150})
def bundle_budget(before: dict, after: dict, limits: dict, budget: int) -> dict:
    keys = sorted(before.keys() | after.keys())
    require(budget >= 0 and len(keys) <= 512 and
            all(type(x) is int and x >= 0 for d in (before, after, limits) for x in d.values()),
            "Use nonnegative byte sizes, limits and at most 512 distinct files")
    total = sum(after.values())
    return {"growth": total-sum(before.values()), "headroom": budget-total,
            "over": {k: n-limits[k] for k, n in after.items() if n > limits.get(k, n)},
            "delta": {k: after.get(k, 0)-before.get(k, 0) for k in keys}}


@tool("build.cache_savings", "Compare CI cache retrieval and population costs with estimated uncached step seconds",
      {"uncached": [10, 7, 4], "hits": [True, False, True], "read": [1, 1, 2], "write": [0, 2, 0]},
      {"saved": 8, "slower": [1], "actual": 13})
def cache_savings(uncached: list[float], hits: list, read: list[float], write: list[float]) -> dict:
    _aligned(uncached, hits, read, write)
    require(all(type(x) is bool for x in hits) and min(uncached+read+write) >= 0,
            "Use hit flags and nonnegative times")
    actual = [r+w+(0 if ok else base) for base, ok, r, w in zip(uncached, hits, read, write)]
    return {"saved": sum(uncached)-sum(actual), "hitRate": sum(hits)/len(hits), "actual": sum(actual),
            "slower": [i for i, x in enumerate(actual) if x > uncached[i]]}


@tool("build.retention_plan", "Estimate reclaimable artifact bytes under age limits with pinned rows and newest builds retained",
      {"ages": [1, 30, 31, 40], "sizes": [1, 2, 4, 8], "pinned": [2], "max_age": 14, "keep_latest": 2},
      {"expired": [3], "reclaimable": 8})
def retention_plan(ages: list[int], sizes: list[int], pinned: list[int], max_age: int, keep_latest: int) -> dict:
    _aligned(ages, sizes)
    require(min(ages+sizes+[max_age]) >= 0 and 0 <= keep_latest <= len(ages) and all(0 <= i < len(ages) for i in pinned),
            "Use nonnegative ages and sizes with valid pinned indices and keep count")
    protected = set(pinned) | set(sorted(range(len(ages)), key=ages.__getitem__)[:keep_latest])
    expired = [i for i, a in enumerate(ages) if a > max_age and i not in protected]
    return {"expired": expired, "reclaimable": sum(sizes[i] for i in expired), "protected": sorted(protected)}


@tool("build.backoff", "Plan capped exponential retry delays and worst-case elapsed time including each attempt timeout",
      {"attempts": 5, "initial": 2, "cap": 6, "timeout": 10},
      {"delays": [2, 4, 6, 6], "worstCase": 68})
def backoff(attempts: int, initial: float, cap: float, timeout: float, factor: float = 2) -> dict:
    require(1 <= attempts <= 100 and 0 <= initial <= cap and timeout > 0 and factor >= 1,
            "Use up to 100 attempts, initial within cap, positive timeout and multiplier >= 1")
    delays = []
    delay = initial
    for _ in range(attempts-1):
        delays.append(delay)
        delay = min(cap, delay*factor)
    return {"delays": delays, "worstCase": attempts*timeout+sum(delays)}


@tool("build.delivery_metrics", "Estimate deployment frequency, median commit lead time, change failure rate and median recovery in a day window",
      {"window_days": 2, "commit": [-5, 0, 5], "deployed": [10, 20, 30], "recovered": [None, 26, None]},
      {"deploysPerDay": 1.5, "medianLeadMinutes": 20, "failureRate": 0.3333333333333333, "medianRecoveryMinutes": 6})
def delivery_metrics(window_days: int, commit: list[int], deployed: list[int], recovered: list) -> dict:
    _aligned(commit, deployed, recovered)
    require(window_days > 0 and all(c <= d and 0 <= d < 1440*window_days and
            (r is None or type(r) is int and r >= d) for c, d, r in zip(commit, deployed, recovered)),
            "Use minutes relative to window start. Null recovery means no failure")
    repairs = [r-d for d, r in zip(deployed, recovered) if r is not None]
    return {"deploysPerDay": len(deployed)/window_days,
            "medianLeadMinutes": median(d-c for c, d in zip(commit, deployed)),
            "failureRate": len(repairs)/len(deployed), "medianRecoveryMinutes": median(repairs) if repairs else None}


@tool("build.runner_usage", "Aggregate occupied runner minutes, step-rounded billable minutes and utilization across nonoverlapping jobs",
      {"runners": ["x", "x", "y"], "starts": [0, 60, 10], "ends": [30, 130, 40], "window_seconds": 180},
      {"occupiedSeconds": 130, "billableMinutes": 4})
def runner_usage(runners: list[str], starts: list[int], ends: list[int], window_seconds: int) -> dict:
    _aligned(runners, starts, ends)
    require(all(runners) and all(0 <= a < b <= window_seconds for a, b in zip(starts, ends)),
            "Use named runners and positive job intervals within window")
    last, occupied, billed = {}, Counter(), 0
    for i in sorted(range(len(runners)), key=starts.__getitem__):
        name = runners[i]
        require(starts[i] >= last.get(name, 0), "Job overlap on same runner")
        last[name] = ends[i]
        seconds = ends[i]-starts[i]
        occupied[name] += seconds
        billed += (seconds+59)//60
    return {"occupiedSeconds": sum(occupied.values()), "billableMinutes": billed,
            "utilization": {k: v/window_seconds for k, v in occupied.items()}}


@tool("build.queue_delay", "Separate CI wait from execution time with median and nearest-rank p95 and queue target misses",
      {"submitted": [0, 10], "started": [2, 20], "finished": [5, 22], "target": 5},
      {"medianWait": 6, "p95Wait": 10, "late": [1], "medianRun": 2.5})
def queue_delay(submitted: list[int], started: list[int], finished: list[int], target: int) -> dict:
    _aligned(submitted, started, finished)
    require(target >= 0 and all(a <= b <= c for a, b, c in zip(submitted, started, finished)),
            "Use ordered submission, start and finish times")
    waits = [b-a for a, b in zip(submitted, started)]
    return {"medianWait": median(waits), "p95Wait": sorted(waits)[ceil(.95*len(waits))-1],
            "late": [i for i, w in enumerate(waits) if w > target],
            "medianRun": median(c-b for b, c in zip(started, finished))}


@tool("build.required_checks", "Evaluate required CI status checks by name, distinguishing missing, failed and still pending checks",
      {"required": ["lint", "tests", "docs"], "checks": {"lint": "pass", "tests": "pending"}},
      {"missing": ["docs"], "pending": ["tests"], "ready": False})
def required_checks(required: list[str], checks: dict) -> dict:
    require(required and all(required) and len(required) == len(set(required)) and
            all(s in ("pass", "fail", "pending", "cancelled", "skip") for s in checks.values()),
            "Use unique names and pass, fail, pending, cancelled or skip statuses")
    return {"missing": [k for k in required if k not in checks],
            "pending": [k for k in required if checks.get(k) == "pending"],
            "failed": [k for k in required if checks.get(k) in ("fail", "cancelled", "skip")],
            "ready": all(checks.get(k) == "pass" for k in required)}


@tool("build.pairwise_gaps", "Find untested option pairs across a discrete configuration test matrix with explicit axes",
      {"axes": {"os": ["x", "y"], "ui": ["a", "b"]}, "tested": [{"os": "x", "ui": "a"}, {"os": "y", "ui": "a"}]},
      {"coverage": .5, "missing": [["os", "x", "ui", "b"], ["os", "y", "ui", "b"]]})
def pairwise_gaps(axes: dict, tested: list) -> dict:
    keys = sorted(axes)
    require(2 <= len(keys) <= 20 and all(0 < len(k) <= 40 for k in keys), "Use 2 to 20 axes")
    for options in axes.values():
        require(type(options) is list and options and all(type(x) is str and 0 < len(x) <= 40 for x in options)
                and len(set(options)) == len(options), "Use distinct string options")
    pairs = [(k, j) for i, k in enumerate(keys) for j in keys[i+1:]]
    total = sum(len(axes[k])*len(axes[j]) for k, j in pairs)
    require(total <= 8192, "Over 8192 pairs")
    seen = set()
    for row in tested:
        require(type(row) is dict and row.keys() == axes.keys() and all(row[k] in axes[k] for k in keys),
                "Use a complete assignment for every test")
        seen.update((k, row[k], j, row[j]) for k, j in pairs)
    missing = [[k, x, j, y] for k, j in pairs for x in axes[k] for y in axes[j] if (k, x, j, y) not in seen]
    return {"coverage": len(seen)/total, "missingCount": len(missing), "missing": missing[:512]}
