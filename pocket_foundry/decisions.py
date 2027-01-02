"""Pure local decision tools. Monetary inputs are whole units or decimal cents."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import random


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _fields(data, required, optional=()):
    _check(type(data) is dict and set(required) <= set(data) <= set(required) | set(optional),
           "Expected fields " + ", ".join(required) + ". Optional fields " + ", ".join(optional))


def _int(n, low=0, high=1_000_000):
    _check(type(n) is int and low <= n <= high, f"Expected integer between {low} and {high}.")
    return n


def _cents(x):
    _check(type(x) in (int, float) and 0 <= x <= 1_000_000, "Use a nonnegative price or cost up to 1000000.")
    try:
        amount = Decimal(str(x)) * 100
        _check(amount == int(amount), "Supply monetary amounts to at most two decimal places.")
        return int(amount)
    except InvalidOperation:
        raise ValueError("Invalid monetary amount.") from None


def _break_even(fixed, contribution):
    if not fixed:
        return 0
    return (fixed + contribution - 1) // contribution if contribution > 0 else None


def _seats(capacity, booked):
    return dict(capacity=capacity, booked=booked, available=max(0, capacity - booked),
                oversold=max(0, booked - capacity))


def capacity(data):
    _fields(data, ["capacity", "booked"], ["price", "fixed_cost", "unit_cost"])
    result = _seats(_int(data["capacity"]), _int(data["booked"]))
    price, fixed, unit = (_cents(data.get(k, 0)) for k in ("price", "fixed_cost", "unit_cost"))
    seats = min(result["booked"], result["capacity"])
    result.update(served=seats, revenue=seats * price / 100,
                  profit=(seats * (price - unit) - fixed) / 100,
                  break_even_units=_break_even(fixed, price - unit),
                  status="oversold" if result["oversold"] else "sold_out" if not result["available"] else "open")
    return result


def simulate(data):
    _fields(data, ["capacity", "price", "fixed_cost", "demand", "unit_cost"], ["trials", "seed"])
    cap, price, fixed = _int(data["capacity"]), _cents(data["price"]), _cents(data["fixed_cost"])
    n, seed = _int(data.get("trials", 1000), 1, 50000), _int(data.get("seed", 0), 0, 2**32 - 1)
    for k in ("demand", "unit_cost"):
        _check(type(data[k]) is list and len(data[k]) == 2, f"Supply [low, high] for {k}.")
    lo, hi = map(_int, data["demand"])
    cheap, costly = map(_cents, data["unit_cost"])
    _check(lo <= hi and cheap <= costly, "Range endpoints must be sorted.")
    rng = random.Random(seed)
    profits = []
    lost = costs_swing = demand_swing = 0
    for _ in range(n):
        demand, cost = rng.randint(lo, hi), rng.randint(cheap, costly)
        sold = min(cap, demand)
        profits.append(sold * (price - cost) - fixed)
        lost += demand > cap
        costs_swing += sold * (costly - cheap)
        demand_swing += (min(hi, cap) - min(lo, cap)) * (price - cost)
    profits.sort()
    return dict(seed=seed, trials=n, assumptions="Independent discrete uniform demand and unit cost in cents. Sales capped at capacity.",
                mean_profit=round(sum(profits) / n / 100, 4),
                profit_quantiles={f"p{p}": profits[(p * n + 99) // 100 - 1] / 100 for p in (5, 50, 95)},
                loss_rate=sum(x < 0 for x in profits) / n, unmet_demand_rate=lost / n,
                break_even_units={"low_cost": _break_even(fixed, price - cheap),
                                  "high_cost": _break_even(fixed, price - costly)},
                mean_profit_change_low_to_high={"demand": round(demand_swing / n / 100, 4),
                                                "unit_cost": round(-costs_swing / n / 100, 4)})


def _label(s):
    _check(type(s) is str and 1 <= len(s) <= 80 and s.strip() == s and s.isprintable(),
           "Use a short, nonempty identifier.")
    return s


def replay(data):
    _fields(data, ["capacity", "booked", "events"], ["what_if"])
    start = _seats(_int(data["capacity"]), _int(data["booked"]))
    events, extra = data["events"], data.get("what_if", [])
    _check(type(events) is list and type(extra) is list and len(events) + len(extra) <= 1000,
           "Supply no more than 1000 events in total.")

    def apply(rows):
        cap, bookings = start["capacity"], start["booked"]
        seen, audit = {}, []
        for row in rows:
            _fields(row, ["id", "at", "type", "quantity"])
            key, stamp = _label(row["id"]), _label(row["at"])
            kind = row["type"]
            _check(kind in ("capacity", "booking", "refund"), "Unknown event type.")
            qty = _int(row["quantity"], 0 if kind == "capacity" else 1)
            try:
                at = datetime.fromisoformat(stamp)
                _check(at.tzinfo is not None, "Missing offset.")
                at = at.astimezone(timezone.utc).isoformat()
            except (ValueError, OverflowError):
                raise ValueError("Each event needs an ISO timestamp with a UTC offset.") from None
            event = (at, kind, qty)
            _check(key not in seen or seen[key] == event, "Conflicting events share an ID.")
            seen[key] = event
        # Ties retain the caller's order, including appended scenario events.
        for key, (at, kind, qty) in sorted(seen.items(), key=lambda pair: pair[1][0]):
            if kind == "capacity":
                cap = qty
            else:
                bookings += qty if kind == "booking" else -qty
                _check(0 <= bookings <= 1_000_000, "Refund exceeds bookings or booking limit exceeded.")
            audit.append(dict(id=key, at=at, type=kind, quantity=qty, **_seats(cap, bookings)))
        return dict(state=_seats(cap, bookings), audit=audit, duplicates=len(rows) - len(seen))

    actual = apply(events)
    alternate = apply(events + extra) if extra else actual
    return dict(initial=start, actual=actual, scenario=alternate,
                drift={key: alternate["state"][key] - actual["state"][key] for key in start})


def _graph(rows, limit, required, optional):
    _check(type(rows) is list and 1 <= len(rows) <= limit, f"Supply between 1 and {limit} entries.")
    graph = {}
    for row in rows:
        _fields(row, ["id", *required], ["requires", *optional])
        key, needs = _label(row["id"]), row.get("requires", [])
        _check(key not in graph, "Duplicate identifier.")
        _check(type(needs) is list and len(needs) < limit and all(_label(x) for x in needs)
               and len(set(needs)) == len(needs), "Invalid or repeated prerequisite.")
        graph[key] = set(needs)
    remaining = set(graph)
    _check(all(needs <= remaining for needs in graph.values()), "Unknown prerequisite.")
    while remaining:
        ready = {key for key in remaining if not graph[key] & remaining}
        _check(ready, "Circular dependencies.")
        remaining -= ready
    return graph


def _portfolio(data, competition):
    _fields(data, ["budget", "hours", "features"], ["min_value"])
    rows = data["features"]
    budget, hours, goal = _int(data["budget"]), _int(data["hours"]), _int(data.get("min_value", 0), 0, 16_000_000)
    graph = _graph(rows, 16, ["cost", "hours", "value"], ["mandatory"])
    bits = {key: 1 << i for i, key in enumerate(graph)}
    mandatory = 0
    items = []
    for row in rows:
        _check(type(row.get("mandatory", False)) is bool, "mandatory must be true or false.")
        key = row["id"]
        if row.get("mandatory"):
            mandatory |= bits[key]
        items.append((bits[key], sum(bits[r] for r in graph[key]), _int(row["cost"]),
                      _int(row["hours"]), _int(row["value"])))
    candidates = []
    for mask in range(1 << len(rows)):
        if mask & mandatory != mandatory:
            continue
        cost = time = value = 0
        for bit, dependencies, c, h, v in items:
            if bit & mask:
                if dependencies & mask != dependencies:
                    break
                cost += c
                time += h
                value += v
                if cost > budget or time > hours:
                    break
        else:
            if value >= goal:
                candidates.append((value, cost, time, mask))
    result = dict(feasible=len(candidates), combinations=1 << len(rows))
    if not candidates:
        return dict(**result, status="infeasible", winner=None,
                    reason="No dependency-closed selection meets the mandatory items, limits and minimum value.")

    def review(candidate):
        value, cost, time, mask = candidate
        names = [name for name, bit in bits.items() if mask & bit]
        chosen = [row for row in rows if row["id"] in names]
        # Independent row-based constraint check, without using the optimizer's bitmasks.
        valid = (all(dep in names for row in chosen for dep in row.get("requires", []))
                 and all(not row.get("mandatory") or row in chosen for row in rows)
                 and sum(row["cost"] for row in chosen) == cost <= budget
                 and sum(row["hours"] for row in chosen) == time <= hours
                 and sum(row["value"] for row in chosen) == value >= goal)
        _check(valid, "Portfolio failed independent review.")
        return dict(selected=names, cost=cost, hours=time, value=value, verified=True)

    candidates.sort(key=lambda p: (-p[0], p[1], p[2], p[3]))
    best = candidates[0]
    result.update(status="optimal", winner=review(best),
                  runner_up=review(candidates[1]) if len(candidates) > 1 else None)
    if competition:
        floor = max(goal, (best[0] * 4 + 4) // 5)
        finalists = [p for p in candidates if p[0] >= floor]
        policies = {"impact": lambda p: (-p[0], p[1], p[2]),
                    "economy": lambda p: (p[1], p[2], -p[0]),
                    "speed": lambda p: (p[2], p[1], -p[0])}
        proposals = {}
        for agent, objective in policies.items():
            choice = min(finalists, key=objective)
            proposals[agent] = dict(**review(choice), value_sacrificed=best[0] - choice[0],
                                    cost_saved=best[1] - choice[1], hours_saved=best[2] - choice[2])
        result.update(proposals=proposals, finalist_value_floor=floor,
                      policy="Three deterministic policies retain at least 80% of maximum value. Impact wins with cost and time tie breaks.",
                      distinct_proposals=len({tuple(p["selected"]) for p in proposals.values()}))
    return result


def optimize(data):
    return _portfolio(data, False)


def compete(data):
    return _portfolio(data, True)


def schedule(data):
    _fields(data, ["tasks"], ["resources", "horizon"])
    rows = data["tasks"]
    graph = _graph(rows, 128, ["duration", "resource"], ["deadline"])
    pools = data.get("resources")
    if pools is None:
        pools = {_label(row["resource"]): 1 for row in rows}
    _check(type(pools) is dict and len(pools) <= 128, "Use one worker count per resource.")
    slots = {_label(k): [0] * _int(v, 1, 64) for k, v in pools.items()}
    horizon = _int(data["horizon"], 1, 128_000_000) if "horizon" in data else None
    waiting = {}
    for row in rows:
        _check(_label(row["resource"]) in slots, "Unknown resource.")
        _int(row["duration"], 1)
        if "deadline" in row:
            _int(row["deadline"], 0, 128_000_000)
        waiting[row["id"]] = row

    timeline, finished, misses = [], {}, []
    while waiting:
        choices = []
        for key, row in waiting.items():
            if not graph[key] <= finished.keys():
                continue
            pool = slots[row["resource"]]
            ready = max((finished[parent] for parent in graph[key]), default=0)
            start = max(ready, min(pool))
            choices.append((start, row.get("deadline", 128_000_001), -row["duration"], key, ready))
        start, _, _, key, ready = min(choices)
        row = waiting.pop(key)
        resource = row["resource"]
        slot = slots[resource].index(min(slots[resource]))
        end = start + row["duration"]
        finished[key] = slots[resource][slot] = end
        deadline = row.get("deadline")
        if deadline is not None and end > deadline:
            misses.append({"id": key, "late_by": end - deadline})
        timeline.append(dict(id=key, start=start, end=end, resource=resource, worker=slot + 1,
                             prerequisites=sorted(graph[key]), resource_wait=start - ready, deadline=deadline))
    duration = max(finished.values())
    over = max(0, duration - horizon) if horizon is not None else 0
    return dict(timeline=timeline, duration=duration, missed_deadlines=misses, horizon_overrun=over,
                meets_constraints=not misses and not over,
                policy="Nonpreemptive earliest-start list schedule, then earliest deadline and longest duration. A miss does not prove infeasibility.")


_PORTFOLIO = {"budget": 90, "hours": 12, "min_value": 6, "features": [
    {"id": "platform", "cost": 20, "hours": 2, "value": 3, "mandatory": True},
    {"id": "studio", "cost": 70, "hours": 8, "value": 7, "requires": ["platform"]},
    {"id": "discovery", "cost": 35, "hours": 9, "value": 5, "requires": ["platform"]},
    {"id": "memory", "cost": 60, "hours": 4, "value": 6, "requires": ["platform"]},
]}

TOOLS = {
    "business.capacity": ("Check remaining and oversold seats, capped revenue, profit and break-even volume.",
                          {"capacity": 240, "booked": 184, "price": 40, "fixed_cost": 2000, "unit_cost": 10}, capacity),
    "business.simulate": ("Estimate profit quantiles, losses and sensitivity under seeded uniform demand and cost ranges.",
                          {"capacity": 200, "price": 40, "fixed_cost": 5000, "demand": [120, 270],
                           "unit_cost": [8, 15], "trials": 5000, "seed": 7}, simulate),
    "twin.replay": ("Replay bookings, refunds and capacity changes. Compare with an alternative event history.",
                    {"capacity": 240, "booked": 150,
                     "events": [{"id": "sale", "at": "2026-11-03T18:00:00Z", "type": "booking", "quantity": 34}],
                     "what_if": [{"id": "venue", "at": "2026-11-04T08:00:00Z", "type": "capacity", "quantity": 200}]}, replay),
    "team.optimize": ("Find the best and second best feature sets with costs, hours, prerequisites and mandatory choices.",
                      _PORTFOLIO, optimize),
    "team.compete": ("Compare impact, cost and speed policies over feasible feature sets and independently check each proposal.",
                     _PORTFOLIO, compete),
    "operations.schedule": ("Build a resource-constrained project timeline and report waits, deadlines and overruns.",
                            {"tasks": [{"id": "script", "duration": 2, "resource": "editor"},
                                       {"id": "trailer", "duration": 4, "resource": "editor", "requires": ["script"]},
                                       {"id": "launch", "duration": 1, "requires": ["trailer"], "resource": "host", "deadline": 8}],
                             "resources": {"editor": 1, "host": 1}, "horizon": 10}, schedule),
}
