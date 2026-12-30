"""Bounded, deterministic decision models. All indices are zero-based."""
from bisect import bisect_right
from fractions import Fraction
from math import expm1, factorial, isfinite


def check(ok, message="invalid decision model"):
    if not ok:
        raise ValueError(message)


def integer(x, low=-1_000_000, high=1_000_000):
    check(type(x) is int and low <= x <= high, "integer outside supported range")
    return x


def sequence(x, size=None, cap=64):
    check(type(x) is list and 1 <= len(x) <= cap and (size is None or len(x) == size),
          "invalid array length")
    return x


def vector(x, size=None, cap=64, low=-1_000_000, high=1_000_000):
    return [integer(v, low, high) for v in sequence(x, size, cap)]


def matrix(x, rows=None, cols=None, cap=64, low=-1_000_000, high=1_000_000):
    sequence(x, rows, cap)
    width = len(sequence(x[0], cols, cap))
    return [vector(row, width, cap, low, high) for row in x]


def leaders(values):
    best = max(values)
    return [i for i, value in enumerate(values) if value == best]


def frontier(a):
    # The largest regret equals twice the largest payoff magnitude.
    rows = matrix(a["values"], low=-2_000_000, high=2_000_000)
    directions = sequence(a["directions"], len(rows[0]))
    check(all(v in ("max", "min") for v in directions), "expected max or min")
    rows = [[v if d == "max" else -v for v, d in zip(row, directions)] for row in rows]
    # Strict dominance is acyclic. Equal rows belong to the same layer.
    above = [{i for i, x in enumerate(rows)
              if x != y and all(u >= v for u, v in zip(x, y))} for y in rows]
    remaining = set(range(len(rows)))
    layers = []
    while remaining:
        layer = [i for i in sorted(remaining) if not (above[i] & remaining)]
        check(layer, "inconsistent dominance relation")
        layers.append(layer)
        remaining.difference_update(layer)
    return dict(layers=layers, frontier=layers[0], witness=[min(s, default=None) for s in above])


def regret(a):
    rows = matrix(a["payoffs"])
    best = list(map(max, zip(*rows)))
    regrets = [[b - x for b, x in zip(best, row)] for row in rows]
    worst = list(map(max, regrets))
    return dict(regrets=regrets, worst=worst, optimal=leaders([-v for v in worst]), value=min(worst))


def information(a):
    p = matrix(a["payoffs"])
    counts = matrix(a["counts"], rows=len(p[0]), low=0)
    masses = list(map(sum, counts))
    total = sum(masses)
    signals = [list(c) for c in zip(*counts)]
    check(all(sum(c) > 0 for c in signals), "each signal needs positive mass")
    # Compare exact numerators, including when expected utilities are negative.
    def scores(freq):
        return [sum(x * n for x, n in zip(row, freq)) for row in p]
    prior = scores(masses)
    contingent = [scores(c) for c in signals]
    full = sum(max(column) * m for column, m in zip(zip(*p), masses))
    after = sum(map(max, contingent))
    before = max(prior)
    check(before <= after <= full, "inconsistent information value")
    return dict(prior=[s / total for s in prior], conditional=list(map(leaders, contingent)),
                posterior=[[n / sum(c) for n in c] for c in signals], payoff=before / total,
                signal_gain=(after - before) / total, perfect_gain=(full - before) / total)


def sensitivity(a):
    rows = matrix(a["values"])
    w = vector(a["weights"], len(rows[0]), low=0)
    j = integer(a["criterion"], 0, len(w) - 1)
    other = sum(w) - w[j]
    check(other > 0, "nonselected criteria need positive combined weight")
    totals = [sum(x * y for x, y in zip(r, w)) for r in rows]
    # Scale each affine score by 'other'. A row can win over a closed interval.
    lines = []
    for row, score in zip(rows, totals):
        intercept = score - row[j] * w[j]
        lines.append((intercept, row[j] * other - intercept))
    intervals = []
    for b, m in lines:
        lo, hi = Fraction(0), Fraction(1)
        for c, slope in lines:
            if m == slope and b < c:
                lo = Fraction(2)
                break
            if m > slope:
                lo = max(lo, Fraction(c - b, m - slope))
            if m < slope:
                hi = min(hi, Fraction(c - b, m - slope))
        intervals.append([float(lo), float(hi)] if lo <= hi else None)
    return dict(scores=[v / sum(w) for v in totals], leaders=leaders(totals), intervals=intervals)


def projects(a):
    costs = vector(a["costs"], cap=16, low=0)
    n = len(costs)
    gains = vector(a["benefits"], n)
    limit = integer(a["budget"], 0, 16_000_000)
    rules = []
    for key, wanted in (("requires", True), ("excludes", False)):
        pairs = a[key]
        check(type(pairs) is list and len(pairs) <= n * n)
        masks = [0] * n
        for pair in pairs:
            i, j = vector(pair, 2, low=0, high=n - 1)
            check(i != j and not masks[i] & (1 << j), "self or duplicate rule")
            masks[i] |= 1 << j
        rules.append((masks, wanted))

    best = (0, 0, 0, 0)
    forced = [None] * n
    feasible = 0
    for mask in range(1 << n):
        subset = [i for i in range(n) if mask & (1 << i)]
        cost = sum(costs[i] for i in subset)
        if cost > limit:
            continue
        if any(masks[i] & (~mask if wanted else mask) for masks, wanted in rules for i in subset):
            continue
        value = sum(gains[i] for i in subset)
        feasible += 1
        best = max(best, (value, -cost, -len(subset), -mask))
        for i in subset:
            if forced[i] is None or value > forced[i]:
                forced[i] = value
    return dict(selected=[i for i in range(n) if -best[3] & (1 << i)], benefit=best[0],
                cost=-best[1], feasible_count=feasible,
                inclusion_loss=[None if x is None else best[0] - x for x in forced])


def matching(a):
    allowed = matrix(a["allowed"], low=0)
    check(all(max(row) <= 1 for row in allowed), "compatibility entries must be zero or one")
    graph = [[j for j, ok in enumerate(row) if ok] for row in allowed]
    owner = {}

    def augment(i, seen):
        for j in graph[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in owner or augment(owner[j], seen):
                owner[j] = i
                return True
        return False

    for i in range(len(graph)):
        augment(i, set())
    pairs = sorted([i, j] for j, i in owner.items())
    # Alternating reachability from unmatched rows certifies both the minimum
    # vertex cover and, when rows remain unmatched, their Hall deficiency.
    left = set(range(len(graph))) - set(owner.values())
    right = set()
    queue = list(left)
    for i in queue:
        for j in graph[i]:
            right.add(j)
            check(j in owner, "unresolved augmenting path")
            if owner[j] not in left:
                left.add(owner[j])
                queue.append(owner[j])
    cover = sorted(set(range(len(graph))) - left)
    check(len(cover) + len(right) == len(pairs), "matching certificate failed")
    # An edge of the chosen matching is essential iff deleting it and
    # exposing both endpoints leaves no augmenting path from any free row.
    essential = []
    free = set(range(len(graph))) - set(owner.values())
    for u, v in pairs:
        reachable = free | {u}
        todo = list(reachable)
        replaceable = False
        for i in todo:
            for j in graph[i]:
                if (i, j) == (u, v):
                    continue
                if j == v or j not in owner:
                    replaceable = True
                    break
                if owner[j] not in reachable:
                    reachable.add(owner[j])
                    todo.append(owner[j])
            if replaceable:
                break
        if not replaceable:
            essential.append([u, v])
    return dict(pairs=pairs, size=len(pairs), cover_rows=cover, cover_columns=sorted(right),
                deficient_rows=sorted(left), shortfall=len(left) - len(right),
                essential_pairs=essential)


def rations(a):
    demands = vector(a["demands"], low=0)
    weights = vector(a["weights"], len(demands), low=1)
    supply = integer(a["supply"], 0, 64_000_000)
    remaining = Fraction(supply)
    mass = sum(weights)
    shares = [None] * len(demands)
    filled = []
    for i in sorted(range(len(demands)), key=lambda j: Fraction(demands[j], weights[j])):
        shares[i] = min(Fraction(demands[i]), remaining * weights[i] / mass)
        if shares[i] == demands[i]:
            filled.append(i)
        remaining -= shares[i]
        mass -= weights[i]
    check(remaining == max(0, supply - sum(demands)))
    return dict(shares=list(map(float, shares)), filled=sorted(filled), unallocated=int(remaining))


def timeline(a):
    windows = sequence(a["windows"], cap=512)
    gains = vector(a["benefits"], len(windows), cap=512)
    gap = integer(a["gap"], 0)
    jobs = []
    for i, pair in enumerate(windows):
        start, end = vector(pair, 2)
        check(start < end, "empty window")
        jobs.append((end, start, i))
    jobs.sort()
    ends = [j[0] for j in jobs]
    dp = [(0, [])]
    for k, (_, start, i) in enumerate(jobs):
        base, selected = dp[bisect_right(ends, start - gap, 0, k)]
        take = (base + gains[i], selected + [i])
        dp.append(take if take[0] > dp[-1][0] else dp[-1])
    return dict(benefit=dp[-1][0], selected=dp[-1][1],
                occupied=sum(windows[i][1] - windows[i][0] for i in dp[-1][1]))


def voting(a):
    w = vector(a["weights"], cap=32, low=0, high=2000)
    quota = integer(a["quota"], 1, min(sum(w), 2000))
    n = len(w)
    # Coefficients of product (1 + y*x^weight), truncated below quota.
    ways = [[0] * quota for _ in range(n + 1)]
    ways[0][0] = 1
    for i, weight in enumerate(w):
        for k in range(i, -1, -1):
            for s in range(quota - weight):
                ways[k+1][s + weight] += ways[k][s]
    swings, pivotal = [], []
    for weight in w:
        prev, count, orders = [0] * quota, 0, 0
        for k in range(n):
            # Remove one factor without recomputing the full product.
            prev = [v - (prev[s - weight] if s >= weight else 0)
                    for s, v in enumerate(ways[k])]
            critical = sum(prev[max(0, quota - weight):])
            count += critical
            orders += critical * factorial(k) * factorial(n - k - 1)
        swings.append(count)
        pivotal.append(orders)
    check(sum(pivotal) == factorial(n), "pivotal count mismatch")
    return dict(swings=swings, banzhaf=[x / sum(swings) for x in swings],
                shapley_shubik=[x / factorial(n) for x in pivotal])


def policy(a):
    reward = matrix(a["rewards"], cap=12)
    states, actions = len(reward), len(reward[0])
    trans = [matrix(row, rows=actions, cols=states, cap=12, low=0)
             for row in sequence(a["transitions"], states)]
    check(all(sum(dist) == 100 for row in trans for dist in row),
          "each action's transition percentages must sum to 100")
    steps = integer(a["horizon"], 1, 32)
    values = vector(a["terminal"], states)
    chosen, scale = [], 1
    for _ in range(steps):
        # Keep exact integer numerators until the final conversion.
        scale *= 100
        table = [[r * scale + sum(p * v for p, v in zip(dist, values))
                  for r, dist in zip(row, transition)] for row, transition in zip(reward, trans)]
        values = list(map(max, table))
        chosen.append([row.index(v) for row, v in zip(table, values)])
    return dict(values=[v / scale for v in values], policy=chosen[::-1])


def consensus(a):
    ballots = sequence(a["ballots"])
    n = len(sequence(ballots[0], cap=14))
    before = [[0] * n for _ in range(n)]
    for row in ballots:
        vector(row, n, low=0, high=n - 1)
        check(len(set(row)) == n, "each ballot must be a permutation")
        for k, i in enumerate(row):
            for j in row[k+1:]:
                before[i][j] += 1
    # Place candidate i first, paying for all votes that prefer a later j to i.
    losses = [0] * (1 << n)
    counts = [1] + [0] * ((1 << n) - 1)
    first = [0] * (1 << n)
    for mask in range(1, 1 << n):
        options = [j for j in range(n) if mask & (1 << j)]
        best = None
        for i in options:
            rest = mask ^ (1 << i)
            cost = losses[rest] + sum(before[j][i] for j in options)
            if best is None or cost < best:
                best, first[mask], counts[mask] = cost, i, counts[rest]
            elif cost == best:
                counts[mask] += counts[rest]
        losses[mask] = best
    ranking, mask = [], (1 << n) - 1
    while mask:
        ranking.append(first[mask])
        mask ^= 1 << first[mask]
    return dict(ranking=ranking, disagreements=losses[-1], tied_orders=counts[-1], pairwise=before)


def staffing(a):
    arrivals, service, deadline, target = [a[k] for k in ("arrivals", "service", "deadline", "target")]
    for x in (arrivals, service, deadline, target):
        check(type(x) in (int, float) and 0 <= x <= 1_000_000 and isfinite(x))
    check(min(arrivals, service) >= 1e-8 and 0 < target < 1)
    limit = integer(a["limit"], 1, 512)
    load = arrivals / service
    blocking, levels = 1.0, []
    for c in range(1, limit + 1):
        blocking = load * blocking / (c + load * blocking)
        spare = c * service - arrivals
        if spare <= 0:
            continue
        # Erlang C for a stationary queue with Poisson arrivals and IID
        # exponential service. The deadline applies to waiting, not completion.
        slack = spare / (c * service)
        denominator = slack * (1 - blocking) + blocking
        wait = blocking / denominator
        immediate = slack * (1 - blocking) / denominator
        level = min(1.0, immediate - wait * expm1(-spare * deadline))
        levels.append(dict(workers=c, probability_wait=wait, service_level=level))
        if level >= target:
            return dict(feasible=True, workers=c, levels=levels)
    return dict(feasible=False, workers=0, levels=levels)


def spec(fn, description, inputs, outputs, example):
    def run(args):
        check(type(args) is dict and args.keys() == inputs.keys(), "missing or unexpected field")
        return fn(args)

    return dict(description=description, inputs=inputs, outputs=outputs, example=example, run=run)


A, I, N, B = "array", "integer", "number", "boolean"
ROUTES = {
    "decision.frontier": spec(
        frontier, "Pareto-sort all options into dominance layers with witnesses. Integer rows, "
        "one min or max direction per column.",
        dict(values=A, directions=A), dict(layers=A, frontier=A, witness=A),
        dict(values=[[3, 7], [5, 9], [5, 5], [6, 4]], directions=["min", "max"])),
    "decision.regret": spec(
        regret, "Find minimax regret and worst lost utility per option across discrete scenarios. "
        "Use one integer payoff row per option. Higher is better.",
        dict(payoffs=A), dict(regrets=A, worst=A, optimal=A, value=I),
        dict(payoffs=[[10, 0], [4, 7], [1, 9]])),
    "decision.information": spec(
        information, "Price a noisy experiment by expected value of sample and perfect information. "
        "Integer payoffs by option and state. Joint counts by state and signal.",
        dict(payoffs=A, counts=A),
        dict(prior=A, conditional=A, posterior=A, payoff=N, signal_gain=N, perfect_gain=N),
        dict(payoffs=[[10, 0], [4, 7], [1, 9]], counts=[[8, 2], [1, 9]])),
    "decision.sensitivity": spec(
        sensitivity, "Find the interval of weight shares where each option can win. Integer benefits "
        "by option and criterion, nonnegative weights, zero-based criterion.",
        dict(values=A, weights=A, criterion=I), dict(scores=A, leaders=A, intervals=A),
        dict(values=[[8, 2], [6, 6], [2, 8]], weights=[2, 3], criterion=0)),
    "decision.projects": spec(
        projects, "Select projects under a budget, dependencies and conflicts. Price forced choices. "
        "Integer arrays, requires pairs [project, prerequisite], excludes pairs [i,j].",
        dict(costs=A, benefits=A, budget=I, requires=A, excludes=A),
        dict(selected=A, benefit=I, cost=I, feasible_count=I, inclusion_loss=A),
        dict(costs=[1, 4, 3, 2], benefits=[-1, 9, 6, 3], budget=6,
             requires=[[1, 0]], excludes=[[1, 2]])),
    "decision.matching": spec(
        matching, "Find essential assignments shared by all maximum matchings, minimum vertex "
        "cover and Hall shortage witness from a 0/1 compatibility matrix.",
        dict(allowed=A), dict(pairs=A, size=I, cover_rows=A, cover_columns=A,
                              deficient_rows=A, shortfall=I, essential_pairs=A),
        dict(allowed=[[1, 0, 0], [1, 0, 0], [0, 1, 1], [0, 1, 0]])),
    "decision.rations": spec(
        rations, "Allocate divisible capacity by weighted max-min fairness up to demand caps. "
        "Integer supply, demands and strictly positive integer weights.",
        dict(demands=A, weights=A, supply=I), dict(shares=A, filled=A, unallocated=I),
        dict(demands=[1, 8, 9], weights=[1, 1, 2], supply=10)),
    "decision.timeline": spec(
        timeline, "Choose the maximum-benefit subset of fixed half-open [start,end] bookings on one "
        "resource with a minimum gap. All inputs use integer units.",
        dict(windows=A, benefits=A, gap=I), dict(benefit=I, selected=A, occupied=I),
        dict(windows=[[0, 5], [0, 2], [3, 5], [5, 6]], benefits=[8, 5, 6, 2], gap=1)),
    "decision.voting": spec(
        voting, "Measure weighted quota voting power by critical coalitions, normalized Banzhaf "
        "and Shapley-Shubik pivotal probabilities. Nonnegative integer weights.",
        dict(weights=A, quota=I), dict(swings=A, banzhaf=A, shapley_shubik=A),
        dict(weights=[3, 2, 2, 1], quota=5)),
    "decision.policy": spec(
        policy, "Solve a finite-horizon Markov decision process. Integer rewards by state and action, "
        "transition percentages by state, action, next state and integer terminal utilities.",
        dict(rewards=A, transitions=A, terminal=A, horizon=I), dict(values=A, policy=A),
        dict(rewards=[[5, 2], [-1, -3]], transitions=[[[70, 30], [95, 5]], [[0, 100], [100, 0]]],
             terminal=[3, 0], horizon=4)),
    "decision.consensus": spec(
        consensus, "Compute an exact Kemeny consensus ranking minimizing total pairwise disagreements "
        "and count optimal ties. Each ballot lists all option indices in preference order.",
        dict(ballots=A), dict(ranking=A, disagreements=I, tied_orders=I, pairwise=A),
        dict(ballots=[[0, 1, 2], [1, 2, 0], [2, 0, 1]])),
    "decision.staffing": spec(
        staffing, "Size a stationary M/M/c queue to meet a target probability of starting service by "
        "a waiting deadline. Rates per unit time, deadline in the same unit, worker limit.",
        dict(arrivals=N, service=N, deadline=N, target=N, limit=I),
        dict(feasible=B, workers=I, levels=A),
        dict(arrivals=15, service=6, deadline=0.1, target=0.9, limit=10)),
}
