"""Operational service records. Times are elapsed integer units, ordered by time then row."""
from collections import Counter, defaultdict
from statistics import median

from lab_core import require, tool


def _aligned(*arrays):
    require(arrays[0] and all(len(a) == len(arrays[0]) for a in arrays), "Use nonempty aligned arrays")


def _groups(ids, times):
    _aligned(ids, times)
    out = {}
    for i, key in enumerate(ids):
        require(0 < len(key) <= 100, "Use 1 to 100 character IDs")
        out.setdefault(key, []).append(i)
    for idx in out.values():
        idx.sort(key=lambda i: times[i])
    return out


def _events(events, known):
    require(events, "Supply ticket events")
    for e in events:
        require(type(e) is dict and set(e) == {"id", "time", "event"} and type(e["id"]) is str and
                type(e["time"]) is int and type(e["event"]) is str and e["event"] in known,
                "Use id, integer time and an event from "+", ".join(sorted(known)))
    return _groups([e["id"] for e in events], [e["time"] for e in events])


_CHAT = {"customer", "agent", "bot", "note"}
_LIFECYCLE = {"open", "pause", "resume", "resolve", "reopen"}
_SAMPLE = [{"id": "a", "time": 4, "event": "customer"}, {"id": "a", "time": 7, "event": "bot"},
           {"id": "a", "time": 9, "event": "agent"}, {"id": "b", "time": 5, "event": "customer"}]
_STATUS = [{"id": "a", "time": 1, "event": "open"}, {"id": "a", "time": 3, "event": "pause"},
           {"id": "a", "time": 7, "event": "resume"}, {"id": "a", "time": 9, "event": "resolve"}]


@tool("support.first_reply", "Measure first human response after customer contact, excluding bots and notes and censoring unanswered tickets",
      {"events": _SAMPLE, "as_of": 12}, {"answered": [["a", 5]], "unanswered": [["b", 7]], "median": 5})
def first_reply(events: list, as_of: int) -> dict:
    groups = _events(events, _CHAT)
    require(max(e["time"] for e in events) <= as_of, "As-of time must include all messages")
    answered, waiting, no_customer = [], [], []
    for key, idx in groups.items():
        start = None
        for i in idx:
            row = events[i]
            if row["event"] == "customer" and start is None:
                start = row["time"]
            if row["event"] == "agent" and start is not None:
                answered.append([key, row["time"]-start])
                break
        else:
            if start is None:
                no_customer.append(key)
            else:
                waiting.append([key, as_of-start])
    return {"answered": answered, "unanswered": waiting, "noCustomer": no_customer,
            "median": median(t for _, t in answered) if answered else None}


@tool("support.dialogue", "Measure customer and agent conversation turns, unanswered last turns and longest customer message streak",
      {"events": _SAMPLE}, {"turns": [["a", 2, 1], ["b", 1, 1]], "awaitingAgent": ["b"]})
def dialogue(events: list) -> dict:
    turns, awaiting = [], []
    for key, idx in _events(events, _CHAT).items():
        prev, longest, count, current = None, 0, 0, 0
        for i in idx:
            speaker = events[i]["event"]
            if speaker not in ("customer", "agent"):
                continue
            if speaker != prev:
                count += 1
                prev = speaker
                current = 0
            if speaker == "customer":
                current += 1
                longest = max(longest, current)
        turns.append([key, count, longest])
        if prev == "customer":
            awaiting.append(key)
    return {"columns": ["id", "turnCount", "longestCustomerRun"], "turns": turns, "awaitingAgent": awaiting}


def _states(events):
    allowed = {None: {"open": "active"}, "active": {"pause": "paused", "resolve": "resolved"},
               "paused": {"resume": "active"}, "resolved": {"reopen": "active"}}
    for key, idx in _events(events, _LIFECYCLE).items():
        state, bad, transitions = None, [], []
        for i in idx:
            e = events[i]
            if e["event"] in allowed[state]:
                state = allowed[state][e["event"]]
                transitions.append((e["time"], state))
            else:
                bad.append(i)
        yield key, bad, transitions


@tool("support.lifecycle", "Validate open, pause, resume, resolve and reopen ticket state transitions and list ignored invalid rows",
      {"events": [*_STATUS, {"id": "a", "time": 11, "event": "resume"}]},
      {"invalid": [4], "states": [["a", "resolved"]]})
def lifecycle(events: list) -> dict:
    invalid, final = [], []
    for key, errors, steps in _states(events):
        invalid.extend(errors)
        final.append([key, steps[-1][1] if steps else None])
    return {"invalid": sorted(invalid), "states": final}


@tool("support.resolution_clock", "Evaluate active resolution time against a target, stopping the clock during pauses and resolved periods",
      {"events": _STATUS, "as_of": 15, "target": 4}, {"times": [["a", 4, 4, "met"]]})
def resolution_clock(events: list, as_of: int, target: int) -> dict:
    require(target > 0, "Use a positive resolution target")
    rows = []
    for key, errors, steps in _states(events):
        require(not errors and steps[-1][0] <= as_of, "Correct invalid transitions or future events first")
        elapsed = Counter()
        for (t, state), (end, _) in zip(steps, steps[1:]+[(as_of, None)]):
            elapsed[state] += end-t
        status = "met" if steps[-1][1] == "resolved" else "pending"
        if elapsed["active"] > target:
            status = "breach"
        rows.append([key, elapsed["active"], elapsed["paused"], status])
    return {"columns": ["id", "active", "paused", "status"], "times": rows}


@tool("support.reopens", "Calculate reopen incidence among previously resolved tickets and time from closure to each reopen",
      {"events": [*_STATUS, {"id": "a", "time": 14, "event": "reopen"}]},
      {"reopened": 1, "rate": 1, "delays": [["a", 5]]})
def reopens(events: list) -> dict:
    delays, resolved, reopened = [], 0, 0
    for key, errors, steps in _states(events):
        require(not errors, "Correct invalid transitions first")
        closes = [i for i, (_, state) in enumerate(steps) if state == "resolved"]
        resolved += bool(closes)
        reopened += any(i+1 < len(steps) for i in closes)
        for i in closes:
            if i+1 < len(steps):
                delays.append([key, steps[i+1][0]-steps[i][0]])
    return {"reopened": reopened, "resolved": resolved, "delays": delays, "rate": reopened/resolved if resolved else None}


@tool("support.handoff_loops", "Identify tickets returned to previous owners and count transfers ignoring repeated assignment events",
      {"tickets": ["x"]*4, "owners": ["a", "a", "b", "a"], "times": [0, 1, 2, 3]},
      {"returns": [3], "transfers": [["x", 2]]})
def handoff_loops(tickets: list[str], owners: list[str], times: list[int]) -> dict:
    _aligned(tickets, owners)
    require(all(owners), "Use named owners")
    returns, transfers = [], []
    for key, idx in _groups(tickets, times).items():
        previous, seen, changes = None, set(), 0
        for i in idx:
            if owners[i] != previous:
                changes += previous is not None
                if owners[i] in seen:
                    returns.append(i)
                previous = owners[i]
                seen.add(previous)
        transfers.append([key, changes])
    return {"returns": sorted(returns), "transfers": transfers}


@tool("support.backlog", "Reconstruct open tickets and oldest pending age at specified checkpoints from opening and nullable closing times",
      {"opened": [0, 4], "closed": [7, None], "checkpoints": [3, 6, 9]},
      {"counts": [1, 2, 1], "oldest": [3, 6, 5]})
def backlog(opened: list[int], closed: list, checkpoints: list[int]) -> dict:
    _aligned(opened, closed)
    require(all(b is None or (type(b) is int and a <= b) for a, b in zip(opened, closed)),
            "Close times should follow opens or remain null")
    counts, oldest = [], []
    for t in checkpoints:
        ages = [t-a for a, b in zip(opened, closed) if a <= t and (b is None or t < b)]
        counts.append(len(ages))
        oldest.append(max(ages, default=None))
    return {"counts": counts, "oldest": oldest}


@tool("support.triage", "Rank pending tickets by least resolution slack using remaining effort and priority-specific targets",
      {"opened": [0, 2], "priorities": ["low", "urgent"], "targets": {"low": 20, "urgent": 4},
       "remaining": [4, 3], "now": 4}, {"order": [1, 0], "slack": [12, -1], "atRisk": [1]})
def triage(opened: list[int], priorities: list[str], targets: dict, remaining: list[int], now: int) -> dict:
    _aligned(opened, priorities, remaining)
    require(min(remaining) >= 0 and max(opened) <= now and
            all(type(targets.get(k)) is int and targets[k] > 0 for k in priorities), "Check targets, effort and open times")
    slack = [a+targets[p]-now-r for a, p, r in zip(opened, priorities, remaining)]
    order = sorted(range(len(opened)), key=lambda i: (slack[i], opened[i]))
    return {"order": order, "slack": slack, "atRisk": [i for i in order if slack[i] < 0]}


@tool("support.contact_resolution", "Estimate first contact resolution from repeat customer and issue contacts within a follow-up horizon",
      {"customers": ["a", "a", "b", "c"], "issues": ["x", "x", "y", "z"], "times": [1, 3, 2, 9],
       "window": 4, "as_of": 10}, {"resolved": [2], "repeat": [0], "censored": [3], "rate": .5})
def contact_resolution(customers: list[str], issues: list[str], times: list[int], window: int, as_of: int) -> dict:
    _aligned(customers, issues, times)
    require(window > 0 and as_of >= max(times), "Supply a positive window and a complete observation cutoff")
    seen = {}
    for i in sorted(range(len(times)), key=times.__getitem__):
        seen.setdefault((customers[i], issues[i]), []).append(i)
    cleared, repeats, censored = [], [], []
    for idx in seen.values():
        first = idx[0]
        if len(idx) > 1 and times[idx[1]]-times[first] <= window:
            repeats.append(first)
        elif times[first]+window > as_of:
            censored.append(first)
        else:
            cleared.append(first)
    n = len(cleared)+len(repeats)
    return {"resolved": sorted(cleared), "repeat": sorted(repeats), "censored": sorted(censored),
            "rate": len(cleared)/n if n else None}


@tool("support.abandonment", "Measure call abandonment after excluding short abandoned waits and compute answered service level",
      {"waits": [2, 5, 15, 20], "answered": [False, True, False, True], "short": 3, "target": 10},
      {"abandoned": 1, "excluded": 1, "answeredWithin": 1, "serviceLevel": 0.3333333333333333})
def abandonment(waits: list[int], answered: list, short: int, target: int) -> dict:
    _aligned(waits, answered)
    require(0 <= short <= target and min(waits) >= 0 and all(type(x) is bool for x in answered),
            "Supply nonnegative waits, ordered thresholds and boolean answer flags")
    quick = sum(t < short and not ok for t, ok in zip(waits, answered))
    within = sum(t <= target and ok for t, ok in zip(waits, answered))
    eligible = len(waits)-quick
    failed = eligible-sum(answered)
    return {"abandoned": failed, "excluded": quick, "eligible": eligible, "answeredWithin": within,
            "abandonment": failed/eligible if eligible else None, "serviceLevel": within/eligible if eligible else None}


@tool("support.net_promoter", "Compute net promoter score on 0–10 survey responses with detractor, passive and promoter indices",
      {"ratings": [0, 7, 9, 10]}, {"score": 25, "promoters": [2, 3], "detractors": [0]})
def net_promoter(ratings: list[int]) -> dict:
    require(ratings and min(ratings) >= 0 and max(ratings) <= 10, "Use integer ratings from 0 to 10")
    detractors = [i for i, x in enumerate(ratings) if x <= 6]
    promoters = [i for i, x in enumerate(ratings) if x >= 9]
    return {"score": 100*(len(promoters)-len(detractors))/len(ratings), "promoters": promoters,
            "detractors": detractors, "passives": [i for i, x in enumerate(ratings) if x in (7, 8)]}


@tool("support.satisfaction", "Summarize channel-level CSAT top-two box shares and survey response rates, keeping unanswered surveys null",
      {"channels": ["web", "web", "chat"], "ratings": [4, None, 2]},
      {"channels": [["web", .5, 1], ["chat", 1, 0]]})
def satisfaction(channels: list[str], ratings: list) -> dict:
    _aligned(channels, ratings)
    require(all(x is None or (type(x) is int and 1 <= x <= 5) for x in ratings), "Use ratings 1 to 5 or null")
    out = []
    for key, idx in _groups(channels, list(range(len(channels)))).items():
        scores = [ratings[i] for i in idx if ratings[i] is not None]
        out.append([key, len(scores)/len(idx), sum(x >= 4 for x in scores)/len(scores) if scores else None])
    return {"columns": ["channel", "responseRate", "satisfiedShare"], "channels": out}


@tool("support.quality_score", "Score binary case review rubrics with excluded criteria and critical-failure overrides",
      {"weights": [2, 1, 1], "checks": [[True, False, None], [False, True, True]], "critical": [0]},
      {"scores": [0.6666666666666666, 0], "criticalFailures": [1]})
def quality_score(weights: list[float], checks: list, critical: list[int]) -> dict:
    require(weights and min(weights) > 0 and checks and all(0 <= i < len(weights) for i in critical),
            "Use positive weights and valid zero-based critical criterion indices")
    scores, failed = [], []
    for i, row in enumerate(checks):
        require(type(row) is list and len(row) == len(weights) and all(type(x) is bool or x is None for x in row),
                "Supply one boolean or null per criterion")
        total = sum(w for w, x in zip(weights, row) if x is not None)
        if any(row[j] is False for j in critical):
            scores.append(0)
            failed.append(i)
        else:
            scores.append(sum(w for w, x in zip(weights, row) if x)/total if total else None)
    return {"scores": scores, "criticalFailures": failed}


@tool("support.self_service", "Measure article sessions without a later contact in the observation window, excluding incomplete follow-up",
      {"visitors": ["a", "b", "c"], "viewed": [0, 2, 8], "contacts": ["a"], "contact_times": [3],
       "as_of": 10, "window": 4}, {"noContact": [1], "linked": [0], "incomplete": [2], "share": .5})
def self_service(visitors: list[str], viewed: list[int], contacts: list[str], contact_times: list[int],
                 as_of: int, window: int) -> dict:
    _aligned(visitors, viewed)
    require(window > 0 and len(contacts) == len(contact_times) and max(viewed+contact_times) <= as_of,
            "Use aligned contacts, positive window and sufficient as-of time")
    times = defaultdict(list)
    for key, t in zip(contacts, contact_times):
        times[key].append(t)
    linked, incomplete, quiet = [], [], []
    for i, (key, t) in enumerate(zip(visitors, viewed)):
        if t+window > as_of:
            incomplete.append(i)
        elif any(t <= u <= t+window for u in times[key]):
            linked.append(i)
        else:
            quiet.append(i)
    n = len(quiet)+len(linked)
    return {"noContact": quiet, "linked": linked, "incomplete": incomplete, "share": len(quiet)/n if n else None}


@tool("support.handle_time", "Break down average contact handle time into talk, hold and after-call work with total labor hours",
      {"talk": [20, 40], "hold": [0, 10], "after": [5, 5]}, {"averageSeconds": 40, "components": [30, 5, 5]})
def handle_time(talk: list[float], hold: list[float], after: list[float]) -> dict:
    _aligned(talk, hold, after)
    require(min(talk+hold+after) >= 0, "Use nonnegative seconds")
    totals = [sum(row) for row in zip(talk, hold, after)]
    return {"averageSeconds": sum(totals)/len(totals), "totals": totals, "hours": sum(totals)/3600,
            "components": [sum(series)/len(series) for series in (talk, hold, after)]}


@tool("support.skill_coverage", "Find qualified staff per request from required skill combinations and identify single-person dependencies",
      {"staff": {"Pat": ["fr", "billing"], "Ari": ["billing"]}, "requests": [["fr", "billing"], ["it"]]},
      {"qualified": [["Pat"], []], "single": [0], "uncovered": [1]})
def skill_coverage(staff: dict, requests: list) -> dict:
    def skills(items):
        require(type(items) is list and all(type(x) is str and x for x in items), "Use skill name arrays")
        return set(items)
    require(staff and requests and len(staff)*len(requests) <= 4096 and all(0 < len(k) <= 40 for k in staff),
            "Supply staff and requests with up to 4096 comparisons")
    profiles = {key: skills(items) for key, items in sorted(staff.items())}
    qualified = [[who for who, known in profiles.items() if needed <= known] for needed in map(skills, requests)]
    return {"qualified": qualified, "single": [i for i, people in enumerate(qualified) if len(people) == 1],
            "uncovered": [i for i, people in enumerate(qualified) if not people]}


@tool("support.callbacks", "Reconcile promised callbacks to first unused subsequent call per contact and identify overdue commitments",
      {"customers": ["a", "a", "b"], "promised": [1, 2, 4], "due": [3, 5, 9],
       "called": ["a"], "actual": [4], "now": 7}, {"late": [0], "overdue": [1], "pending": [2], "matches": [0, None, None]})
def callbacks(customers: list[str], promised: list[int], due: list[int], called: list[str],
              actual: list[int], now: int) -> dict:
    _aligned(customers, promised, due)
    require(len(called) == len(actual) and max(promised+actual) <= now and all(a <= b for a, b in zip(promised, due)),
            "Supply aligned calls, valid deadlines and no future activity")
    unused = set(range(len(called)))
    matches = [None]*len(promised)
    statuses = {"late": [], "onTime": [], "pending": [], "overdue": []}
    for i in sorted(range(len(promised)), key=lambda i: (promised[i], due[i])):
        j = min((j for j in unused if called[j] == customers[i] and actual[j] >= promised[i]),
                key=lambda j: (actual[j], j), default=None)
        if j is None:
            status = "overdue" if now > due[i] else "pending"
        else:
            unused.remove(j)
            matches[i] = j
            status = "late" if actual[j] > due[i] else "onTime"
        statuses[status].append(i)
    return {"matches": matches, "unmatchedCalls": sorted(unused), **statuses}


@tool("support.adherence", "Compare scheduled and actual agent states by time block, weighting adherence by block minutes",
      {"scheduled": ["on", "on", "break"], "actual": ["on", "away", "break"], "minutes": [20, 10, 10]},
      {"adherence": .75, "mismatch": [1], "lostMinutes": 10})
def adherence(scheduled: list[str], actual: list[str], minutes: list[int]) -> dict:
    _aligned(scheduled, actual, minutes)
    require(min(minutes) > 0, "Block minutes must be positive")
    idx = [i for i, pair in enumerate(zip(scheduled, actual)) if pair[0] != pair[1]]
    lost = sum(minutes[i] for i in idx)
    return {"mismatch": idx, "lostMinutes": lost, "adherence": (sum(minutes)-lost)/sum(minutes)}


@tool("support.route_rules", "Route subject lines by first matching literal phrase in ordered rules and surface ambiguous matches",
      {"subjects": ["late shipment", "unknown"], "phrases": ["late", "ship"], "queues": ["delays", "orders"]},
      {"assigned": ["delays", None], "ambiguous": [0], "unrouted": [1]})
def route_rules(subjects: list[str], phrases: list[str], queues: list[str]) -> dict:
    _aligned(phrases, queues)
    require(all(x.strip() for x in phrases) and all(0 < len(x) <= 80 for x in queues), "Provide named phrases and queues")
    terms = [x.casefold() for x in phrases]
    out, conflicting, missing = [], [], []
    for i, s in enumerate(subjects):
        subject = s.casefold()
        matches = [queue for term, queue in zip(terms, queues) if term in subject]
        out.append(matches[0] if matches else None)
        if len(set(matches)) > 1:
            conflicting.append(i)
        if not matches:
            missing.append(i)
    return {"assigned": out, "ambiguous": conflicting, "unrouted": missing}


@tool("support.capacity_gap", "Calculate interval service workload, available agent minutes after shrinkage and carried unfinished effort",
      {"arrivals": [5, 1], "staff": [1, 2], "block_minutes": 30, "handle_minutes": 10},
      {"carry": [20, 0], "idleMinutes": [0, 30]})
def capacity_gap(arrivals: list[int], staff: list[int], block_minutes: int, handle_minutes: float,
                 shrinkage: float = 0) -> dict:
    _aligned(arrivals, staff)
    require(min(arrivals+staff) >= 0 and min(block_minutes, handle_minutes) > 0 and 0 <= shrinkage < 1,
            "Use nonnegative counts, positive times and shrinkage in [0,1)")
    carry, idle, unfinished = [], [], 0
    for count, workers in zip(arrivals, staff):
        gap = unfinished+count*handle_minutes-workers*block_minutes*(1-shrinkage)
        unfinished = max(0, gap)
        carry.append(unfinished)
        idle.append(max(0, -gap))
    return {"carry": carry, "idleMinutes": idle, "remainingMinutes": unfinished}
