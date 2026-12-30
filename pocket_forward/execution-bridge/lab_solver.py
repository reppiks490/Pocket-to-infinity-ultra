"""Bounded offline planning for appointments, staff, inventory and page layout.

All scheduling times are integer minutes in one supplied planning week. Costs
in discrete planning tools are nonnegative integers in the caller's cost unit.
Row and variable indices start at zero. No input is interpreted as code.
"""
from collections import deque, namedtuple
from fractions import Fraction
from itertools import combinations
import math

from lab_core import require, tool


def _integer(v, lo=0, hi=10**8):
    return type(v) is int and lo <= v <= hi


def _ints(values, lo=0, hi=10**8):
    return type(values) is list and all(_integer(x, lo, hi) for x in values)


def _bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length()-1
        mask ^= low


def _compile(domains, durations, rules):
    arcs = []
    for row in rules:
        require(type(row) is list and len(row) == 4, "Each rule is [relation, first event, second event, minutes]")
        kind, i, j, gap = row
        require(_integer(i, 0, len(domains)-1) and _integer(j, 0, len(domains)-1) and i != j,
                "Select two different event indices")
        require(_integer(gap, 0, 10080) and (kind in ("before", "apart", "within")
                or kind in ("same_day", "different_day", "different_start") and gap == 0),
                "Use before, apart or within with a minute gap. Use zero for same_day, different_day or different_start.")
        def allowed(a, b):
            if kind == "before":
                return a+durations[i]+gap <= b
            if kind == "apart":
                return a+durations[i]+gap <= b or b+durations[j]+gap <= a
            if kind == "within":
                return abs(a-b) <= gap
            if kind == "different_start":
                return a != b
            return (a//1440 == b//1440) == (kind == "same_day")
        left, right = [0]*len(domains[i]), [0]*len(domains[j])
        for k, a in enumerate(domains[i]):
            for l, b in enumerate(domains[j]):
                if allowed(a, b):
                    left[k] |= 1 << l
                    right[l] |= 1 << k
        arcs.extend([(i, j, left), (j, i, right)])
    return arcs


class _BudgetReached(Exception):
    pass


@tool("solver.time_slots", "Solve finite appointment domains with before, apart, within, same_day, different_day or different_start rules and diagnose conflicts",
      dict(starts=[[0, 30, 60], [30, 60], [0, 60]], durations=[30, 30, 30],
           rules=[["before", 0, 1, 0], ["apart", 1, 2, 0], ["before", 2, 0, 0]]),
      {"status": "feasible", "solutions": [[30, 60, 0]], "complete": True})
def time_slots(starts: list[list[int]], durations: list[int], rules: list[list],
               max_solutions: int = 5, node_limit: int = 20000):
    n = len(starts)
    require(1 <= n <= 32 and len(durations) == n and _ints(durations, 1, 10080),
            "Use 1–32 events with positive durations in minutes")
    require(all(_ints(row, 0, 10080-d) and 1 <= len(row) <= 32 and len(set(row)) == len(row)
                for row, d in zip(starts, durations)), "Use distinct allowed starts ending within one 10080-minute week")
    require(len(rules) <= 128 and _integer(max_solutions, 1, 32) and _integer(node_limit, 1, 50000),
            "Limit rules to 128, requested solutions to 1–32 and search nodes to 1–50000")
    domains = list(map(sorted, starts))
    arcs = _compile(domains, durations, rules)
    nodes, revisions = 0, 0
    solutions = []

    def search(use, answers, stop):
        """Revise incoming arcs after every change, branch on the smallest domain."""
        incoming = [[] for _ in starts]
        for k in use:
            for idx in (2*k, 2*k+1):
                incoming[arcs[idx][1]].append(idx)
        def visit(masks, queue):
            nonlocal nodes, revisions
            if nodes >= node_limit:
                raise _BudgetReached
            nodes += 1
            while queue:
                i, j, allowed = arcs[queue.popleft()]
                revisions += 1
                if revisions > 250000:
                    raise _BudgetReached
                kept = masks[i]
                for k in _bits(masks[i]):
                    if not allowed[k] & masks[j]:
                        kept ^= 1 << k
                if not kept:
                    return False
                if kept != masks[i]:
                    masks[i] = kept
                    queue.extend(incoming[i])
            candidates = [(m.bit_count(), -len(incoming[i]), i) for i, m in enumerate(masks) if m & (m-1)]
            if not candidates:
                answers.append([row[m.bit_length()-1] for row, m in zip(domains, masks)])
                return len(answers) >= stop
            _, _, i = min(candidates)
            for k in _bits(masks[i]):
                child = masks[:]
                child[i] = 1 << k
                if visit(child, deque(incoming[i])):
                    return True
            return False
        return visit([(1 << len(row))-1 for row in domains], deque(k for row in incoming for k in row))

    active = list(range(len(rules)))
    try:
        truncated = search(active, solutions, max_solutions+1)
        status = "feasible" if solutions else "infeasible"
    except _BudgetReached:
        status, truncated = ("feasible" if solutions else "unknown"), True
    irreducible = False
    conflict = []
    if status == "infeasible":
        # Deletion preserves infeasibility of the remaining set. If the
        # diagnostic budget expires the last known conflict is still valid.
        conflict = active[:]
        try:
            for k in active:
                trial = [j for j in conflict if j != k]
                if not search(trial, [], 1):
                    conflict = trial
            irreducible = True
        except _BudgetReached:
            pass
    return dict(status=status, solutions=solutions[:max_solutions], complete=not truncated,
                conflict_rules=conflict, irreducible=irreducible, nodes=nodes, arc_revisions=revisions,
                convention="Minute starts from week zero. Before and apart include duration plus gap. "
                           "Within compares starts. Day rules compare start days. Conflict indices refer to rules.")


@tool("solver.shift_roster", "Minimize staffing penalties for fixed shifts with team sizes, worker availability, rest gaps and paid-minute limits",
      dict(shifts=[[0, 120, 2], [130, 190, 1], [240, 300, 1]], penalties=[[0, 1, 8], [0, 1, 2], [0, -1, 1]],
           worker_limits=[[60, 180], [60, 180], [60, 120]], rest_min=30),
      {"status": "optimal", "cost": 3, "teams": [[0, 1], [2], [0]], "minutes": [180, 120, 60]})
def shift_roster(shifts: list[list[int]], penalties: list[list[int]], worker_limits: list[list[int]],
                 rest_min: int = 0, search_limit: int = 120000):
    n, m = len(shifts), len(worker_limits)
    require(1 <= n <= 24 and len(penalties) == n and 1 <= m <= 10 and _integer(rest_min, 0, 10080)
            and _integer(search_limit, 1, 300000), "Use 1–24 shifts, 1–10 workers and a bounded search")
    require(all(len(row) == 2 and _ints(row, 0, 10080) and row[0] <= row[1] for row in worker_limits),
            "Provide [minimum, maximum] total paid minutes for each worker")
    require(all(len(row) == 3 and _ints(row, 0, 10080) and row[0] < row[1] and 1 <= row[2] <= min(4, m)
                for row in shifts), "Each shift is [start minute, finish minute, workers needed] with 1–4 workers")
    require(all(len(row) == m and _ints(row, -1) for row in penalties),
            "One cost per shift and worker. Use -1 for unavailable or unqualified workers")
    order = sorted(range(n), key=lambda i: (*shifts[i], i))
    options = []
    for i in order:
        available = [w for w, p in enumerate(penalties[i]) if p >= 0]
        options.append(sorted((sum(penalties[i][w] for w in team), team)
                              for team in combinations(available, shifts[i][2])))
    impossible = [order[t] for t, choices in enumerate(options) if not choices]
    if impossible:
        return dict(status="infeasible", understaffed=impossible, cost=None, teams=[], minutes=[], trials=0)
    # Suffix bounds deliberately ignore future overlaps and competition.
    possible = [[0]*m for _ in range(n+1)]
    lower = [0]*(n+1)
    for t in reversed(range(n)):
        i = order[t]
        d = shifts[i][1]-shifts[i][0]
        possible[t] = [v+(d if penalties[i][w] >= 0 else 0) for w, v in enumerate(possible[t+1])]
        lower[t] = lower[t+1]+options[t][0][0]
    best, teams, hours = math.inf, [], []
    trials = 0
    chosen = [None]*n
    def visit(t, cost, minutes, ready):
        nonlocal best, teams, hours, trials
        if cost+lower[t] >= best or any(minutes[w]+possible[t][w] < worker_limits[w][0] for w in range(m)):
            return
        if t == n:
            best, teams, hours = cost, chosen[:], minutes
            return
        i = order[t]
        start, end, _ = shifts[i]
        for price, team in options[t]:
            if cost+price+lower[t+1] >= best:
                break
            if trials >= search_limit:
                raise _BudgetReached
            trials += 1
            if any(ready[w] > start or minutes[w]+end-start > worker_limits[w][1] for w in team):
                continue
            paid, free = minutes[:], ready[:]
            for w in team:
                paid[w] += end-start
                free[w] = end+rest_min
            chosen[i] = list(team)
            visit(t+1, cost+price, paid, free)
    try:
        visit(0, 0, [0]*m, [0]*m)
        status = "optimal" if teams else "infeasible"
    except _BudgetReached:
        status = "feasible" if teams else "unknown"
    return dict(status=status, cost=best if teams else None, teams=teams, minutes=hours, trials=trials,
                cost_lower_bound=best if status == "optimal" else lower[0],
                convention="Worker indices by input shift. Penalty -1 means unavailable. Feasible alone means budget reached.")


@tool("solver.coverage", "Purchase a least-cost mix of limited staffing templates to meet simultaneous coverage targets in every period",
      dict(demand=[2, 3, 1], templates=[[8, 2, 1, 1, 0], [5, 2, 0, 1, 1], [20, 3, 1, 1, 1]]),
      {"status": "optimal", "cost": 21, "counts": [2, 1, 0], "coverage": [2, 3, 1]})
def coverage(demand: list[int], templates: list[list[int]]):
    width = len(demand)
    require(1 <= width <= 24 and _ints(demand, 0, 1000) and 1 <= len(templates) <= 32,
            "Provide 1–24 integer demands and 1–32 staffing templates")
    require(all(len(row) == width+2 and _ints(row) and row[1] <= 100 and 0 < max(row[2:]) <= 1000
                for row in templates), "Templates are [unit cost, maximum purchases up to 100, coverage per period...]")
    potential = [sum(t[1]*t[i+2] for t in templates) for i in range(width)]
    if any(x < d for x, d in zip(potential, demand)):
        return dict(status="infeasible", cost=None, shortfall=[max(0, d-x) for d, x in zip(demand, potential)])
    states = {tuple(demand): (0, 0, ())}
    steps = 0
    for price, cap, *supply in templates:
        nxt = {}
        for gaps, (cost, used, plan) in states.items():
            bound = min(cap, max((v+s-1)//s for v, s in zip(gaps, supply) if s))
            steps += bound+1
            require(steps <= 300000, "Reduce coverage demand or template options")
            for count in range(bound+1):
                left = tuple(max(0, d-count*s) for d, s in zip(gaps, supply))
                option = cost+count*price, used+count, plan+(count,)
                if left not in nxt or option < nxt[left]:
                    nxt[left] = option
                    require(len(nxt) <= 25000, "Too many coverage states. Reduce the period count or capacities.")
        states = nxt
    cost, units, counts = states[(0,)*width]
    supplied = [sum(k*t[i+2] for k, t in zip(counts, templates)) for i in range(width)]
    return dict(status="optimal", counts=list(counts), cost=cost, units=units, coverage=supplied,
                surplus=[x-d for x, d in zip(supplied, demand)],
                convention="Template rows are [cost, purchase limit, coverage by period...]. Ties use fewer units.")


@tool("solver.lot_plan", "Optimize a multi-period production and stock plan with order setup fees, storage charges and finite capacity",
      dict(periods=[[2, 6, 3, 5, 1], [4, 4, 6, 5, 1]], storage=6),
      {"status": "optimal", "cost": 27, "production": [6, 0], "closing_stock": [4, 0]})
def lot_plan(periods: list[list[int]], storage: int, initial: int = 0, target: int = 0):
    require(_integer(storage, 0, 200) and _integer(initial, 0, storage) and _integer(target, 0, storage),
            "Initial and target stock must fit storage of 0–200 units")
    require(1 <= len(periods) <= 48 and all(len(row) == 5 and _ints(row) for row in periods),
            "Provide up to 48 rows [demand, production limit, unit cost, setup fee, ending-stock holding fee per unit]")
    # A period's closing quantity is sufficient to price every continuation.
    states = {initial: (0, 0, ())}
    for i, (demand, cap, unit, fee, hold) in enumerate(periods):
        nxt = {}
        for stock, (cost, lots, plan) in states.items():
            for closing in range(max(0, stock-demand), min(storage, stock+cap-demand)+1):
                qty = closing+demand-stock
                value = (cost + unit*qty + (fee if qty else 0) + closing*hold, lots+int(qty > 0))
                if closing not in nxt or value < nxt[closing][:2]:
                    nxt[closing] = (*value, plan+(qty,))
        if not nxt:
            return dict(status="infeasible", cost=None, first_short_period=i,
                        shortfall=demand-max(states)-cap)
        states = nxt
    if target not in states:
        return dict(status="infeasible", cost=None, possible_final_range=[min(states), max(states)])
    cost, lots, plan = states[target]
    closing, stock = [], initial
    for qty, row in zip(plan, periods):
        stock += qty-row[0]
        closing.append(stock)
    return dict(status="optimal", cost=cost, orders=lots, production=list(plan), closing_stock=closing,
                convention="Rows give demand, limit, unit cost, order fee and closing stock fee. No backlog or disposal.")


def _decimal(value):
    require(type(value) in (float, int) and abs(value) <= 10**6, "Use finite decimal inputs within ±1000000")
    x = Fraction(str(value))
    require(10**6 % x.denominator == 0, "Use no more than six decimal places")
    return x


def _dot(x, y):
    return sum(a*b for a, b in zip(x, y))


def _minus(x, scale, y):
    return [a - scale*b for a, b in zip(x, y)]


def _inverse(cost):
    """Exact elimination. Positive successive pivots certify positive definiteness."""
    n = len(cost)
    require(all(cost[i][j] == cost[j][i] for i in range(n) for j in range(i)),
            "Use a symmetric quadratic cost matrix")
    rows = [row + [Fraction(i == j) for j in range(n)] for i, row in enumerate(cost)]
    for i in range(n):
        p = rows[i][i]
        require(p > 0, "Use a strictly positive definite quadratic cost matrix")
        rows[i] = [v / p for v in rows[i]]
        for j in range(n):
            if j != i and rows[j][i]:
                rows[j] = _minus(rows[j], rows[j][i], rows[i])
    return [row[n:] for row in rows]


_Face = namedtuple("_Face", "point inverse responses multipliers")


def _tighten(face, rule, index):
    """Satisfy a new equality while retaining earlier tight rows.

    inverse maps a change in benefit to the corresponding change in the
    minimizer on this face. responses stores the changes in multipliers.
    For a dependent row, return its exact linear relation to the tight rows.
    """
    a, b = rule[:-1], rule[-1]
    v = [_dot(row, a) for row in face.inverse]
    scale = _dot(a, v)
    delta = _dot(a, face.point)-b
    coeff = [_dot(row, a) for row in face.responses]
    if scale == 0:
        return None, (coeff, delta)
    step = delta/scale
    unit = [z/scale for z in v]
    point = _minus(face.point, step, v)
    inverse = [_minus(row, k, unit) for row, k in zip(face.inverse, v)]
    responses = [_minus(row, k, unit) for row, k in zip(face.responses, coeff)]
    dual = {j: val-step*k for (j, val), k in zip(face.multipliers.items(), coeff)}
    dual[index] = step
    return _Face(point, inverse, responses+[unit], dual), None


def _certificate(face, index, relation, rows, equal):
    """Prove inconsistency by combining supplied rows to obtain 0 <= -1."""
    coefficients, delta = relation
    if not delta or (index >= equal and delta < 0):
        return None
    weights = [Fraction(0)] * len(rows)
    for j, x in zip(face.multipliers, coefficients):
        weights[j] = -x/delta
    weights[index] = 1/delta
    if any(v < 0 for v in weights[equal:]):
        return None
    combined = [_dot(weights, col) for col in zip(*rows)]
    require(combined[-1] == -1 and not any(combined[:-1]), "Inconsistent diagnostic")
    return dict(status="infeasible", feasible=False, solution=None, objective=None,
                conflict_equalities=[i for i, v in enumerate(weights[:equal]) if v],
                conflict_at_most=[i for i, v in enumerate(weights[equal:]) if v],
                certificate=dict(equalities=list(map(str, weights[:equal])), at_most=list(map(str, weights[equal:])),
                                 weighted_rhs=-1, meaning="Combine rows with these exact weights to obtain 0 <= -1."))


@tool("solver.quadratic", "Minimize strictly convex business cost 0.5 xᵀQx + cᵀx with equality and at-most rows [coefficients..., RHS] and exact feasibility diagnostics",
      dict(quadratic=[[2, 0], [0, 2]], linear=[-12, -8], equalities=[[1, 1, 8]],
           at_most=[[1, 0, 4], [-1, 0, 0], [0, -1, 0]]),
      {"status": "optimal", "solution": [4, 4], "objective": -48, "active_at_most": [0], "at_most_prices": [4, 0, 0]})
def quadratic(quadratic: list[list[float]], linear: list[float], equalities: list[list[float]],
              at_most: list[list[float]]):
    n, equal = len(linear), len(equalities)
    require(1 <= n <= 6 and len(quadratic) == n and all(len(row) == n for row in quadratic),
            "Provide 1–6 production quantities, their linear costs and a square cost matrix")
    require(equal <= 8 and len(at_most) <= 10 and all(len(row) == n+1 for row in equalities+at_most),
            "Supply up to 8 equalities and 10 upper bounds as [coefficients..., right hand side]")
    c = list(map(_decimal, linear))
    q = [list(map(_decimal, row)) for row in quadratic]
    rows = [list(map(_decimal, row)) for row in equalities+at_most]
    inverse = _inverse(q)
    start = _Face([-_dot(row, c) for row in inverse], inverse, [], {})
    for k in range(equal):
        updated, relation = _tighten(start, rows[k], k)
        if updated is None:
            proof = _certificate(start, k, relation, rows, equal)
            if proof:
                return proof
        else:
            start = updated

    examined = 0
    def search(face, first):
        nonlocal examined
        examined += 1
        x = face.point
        slack = [r[-1]-_dot(r[:-1], x) for r in rows]
        prices = [face.multipliers.get(k, Fraction(0)) for k in range(len(rows))]
        if all(z >= 0 for z in slack[equal:]) and all(z >= 0 for z in prices[equal:]):
            # Verify the full first-order conditions in rational arithmetic,
            # independently of the incremental projections used by the search.
            gradient = [_dot(row, x)+v for row, v in zip(q, c)]
            require(not any(slack[:equal]) and not _dot(prices, slack) and
                    all(g+sum(r[j]*p for r, p in zip(rows, prices)) == 0 for j, g in enumerate(gradient)),
                    "Cost optimality check failed")
            objective = (_dot(gradient, x)+_dot(c, x))/2
            return dict(status="optimal", feasible=True, solution=list(map(float, x)),
                        objective=float(objective), exact_solution=list(map(str, x)), exact_objective=str(objective),
                        active_at_most=[k for k, z in enumerate(slack[equal:]) if not z],
                        slack=list(map(float, slack[equal:])), equality_prices=list(map(float, prices[:equal])),
                        at_most_prices=list(map(float, prices[equal:])), exact_prices=list(map(str, prices)),
                        convention="Prices multiply left minus right in the Lagrangian. Equalities precede upper bounds.")
        # Independent tight inequalities suffice for an optimum. A dependent
        # next row can instead witness infeasibility, even at full rank.
        for j in range(first, len(rows)):
            child, relation = _tighten(face, rows[j], j)
            if child is None:
                answer = _certificate(face, j, relation, rows, equal)
            else:
                answer = search(child, j+1)
            if answer:
                return answer
        return None
    result = search(start, equal)
    require(result is not None, "Unable to verify either feasibility or a conflict")
    result["faces_checked"] = examined
    return result


def _closure(size, edges):
    """Tight upper bounds on all guide differences, including the fixed origin."""
    dist = [[0 if i == j else math.inf for j in range(size)] for i in range(size)]
    for a, b, d, _ in edges:
        dist[a][b] = min(dist[a][b], d)
    for k, row in enumerate(dist):
        for i, other in enumerate(dist):
            cost = other[k]
            if cost != math.inf:
                for j, d in enumerate(row):
                    if cost+d < other[j]:
                        other[j] = cost+d
            if other[i] < 0:
                return None
    return dist


def _cycle(size, edges):
    # Every vertex is initially reachable from a virtual source at distance 0.
    dist, prev = [0]*size, [None]*size
    for _ in range(size):
        for edge in edges:
            a, b, d, label = edge
            if dist[a]+d < dist[b]:
                dist[b] = dist[a]+d
                prev[b] = edge
                changed = b
    for _ in range(size):
        changed = prev[changed][0]
    u, cycle = changed, []
    while True:
        a, b, d, label = prev[u]
        cycle.append(dict(rule=label, source=a, target=b, max_difference=d))
        u = a
        if u == changed:
            return list(reversed(cycle))


@tool("solver.layout_guides", "Fit integer layout guides to hard bounds and separation ranges, honoring requested guide positions in priority order",
      dict(bounds=[[0, 100], [0, 100], [0, 100]], gaps=[[0, 1, 30, 50], [1, 2, 50, 70]], edits=[[1, 80], [0, 0]]),
      {"status": "feasible", "positions": [0, 50, 100], "ranges": [[0, 20], [30, 50], [80, 100]]})
def layout_guides(bounds: list[list[int]], gaps: list[list[int]], edits: list[list[int]]):
    n = len(bounds)
    require(1 <= n <= 36 and len(gaps) <= 160 and len(edits) <= n,
            "Use 1–36 guides, up to 160 gaps and at most one edit per guide")
    edges = []
    for i, row in enumerate(bounds):
        require(len(row) == 2 and _ints(row, -10**6, 10**6) and row[0] <= row[1],
                "Guide bounds are [minimum, maximum]")
        edges.extend([(n, i, row[1], ["bound", i, "max"]), (i, n, -row[0], ["bound", i, "min"])])
    for k, row in enumerate(gaps):
        require(len(row) == 4 and _ints(row, -10**6, 10**6) and _ints(row[:2], 0, n-1)
                and row[0] != row[1] and row[2] <= row[3], "A gap is [left guide, right guide, minimum, maximum]")
        i, j, lo, hi = row
        edges.extend([(i, j, hi, ["gap", k, "max"]), (j, i, -lo, ["gap", k, "min"])])
    require(all(len(row) == 2 and _integer(row[0], 0, n-1) and _integer(row[1], -10**6, 10**6) for row in edits)
            and len({row[0] for row in edits}) == len(edits), "Edits are distinct [guide, preferred position] rows")
    dist = _closure(n+1, edges)
    if dist is None:
        cycle = _cycle(n+1, edges)
        return dict(status="infeasible", conflict_cycle=cycle, origin_index=n,
                    contradiction=sum(r["max_difference"] for r in cycle))
    ranges = [[-dist[i][n], dist[n][i]] for i in range(n)]
    applied = []
    for i, target in edits:
        actual = min(dist[n][i], max(-dist[i][n], target))
        edges.extend([(n, i, actual, None), (i, n, -actual, None)])
        applied.append([i, target, actual])
        dist = _closure(n+1, edges)
        require(dist is not None, "Guide edit became inconsistent")
    return dict(status="feasible", positions=[-dist[i][n] for i in range(n)], ranges=ranges, applied=applied,
                convention="Ranges precede edits. Gaps bound right minus left. Earlier edits outrank later edits.")


@tool("solver.flex_row", "Distribute row width among flexible columns subject to limits, gutters and weighted squared deviations from ideal widths",
      dict(width=200, columns=[[20, 80, 90, 1], [20, 80, 150, 2]], gap=10),
      {"status": "optimal", "widths": [90, 100], "left": [0, 100], "cost": 900})
def flex_row(width: float, columns: list[list[float]], gap: float = 0):
    width, gap = _decimal(width), _decimal(gap)
    require(width > 0 and gap >= 0 and 1 <= len(columns) <= 96 and all(len(row) == 4 for row in columns),
            "Provide available width and 1–96 columns [minimum, ideal, maximum, importance]")
    cols = [list(map(_decimal, r)) for r in columns]
    require(all(0 <= lo <= pref <= hi and weight > 0 for lo, pref, hi, weight in cols),
            "Use nonnegative ordered widths and strictly positive importance")
    gutters = (len(cols)-1)*gap
    available = width-gutters
    lo_sum, hi_sum = sum(r[0] for r in cols), sum(r[2] for r in cols)
    if not lo_sum <= available <= hi_sum:
        return dict(status="infeasible", width_range=[float(lo_sum+gutters), float(hi_sum+gutters)],
                    missing=float(max(0, lo_sum-available)), excess=float(max(0, available-hi_sum)))
    # The common price sweeps a continuous piecewise-linear total width.
    def fit(p):
        return [max(lo, min(hi, ideal+p/w)) for lo, ideal, hi, w in cols]
    breaks = sorted({(v-p)*w for l, p, h, w in cols for v in (l, h)})
    a, b = 0, len(breaks)-1
    while b-a > 1:
        mid = (a+b)//2
        if sum(fit(breaks[mid])) < available:
            a = mid
        else:
            b = mid
    left, right = breaks[a], breaks[b]
    low, high = sum(fit(left)), sum(fit(right))
    price = left if high == low else left+(right-left)*(available-low)/(high-low)
    sizes = fit(price)
    require(sum(sizes) == available, "Column widths failed to balance")
    offsets, cursor = [], 0
    for size in sizes:
        offsets.append(float(cursor))
        cursor += size+gap
    return dict(status="optimal", widths=list(map(float, sizes)), left=offsets,
                cost=float(sum(w*(size-ideal)**2 for size, (_, ideal, _, w) in zip(sizes, cols))),
                convention="Columns are [minimum, ideal, maximum, importance]. Larger importance resists changes.")


@tool("solver.label_positions", "Separate an ordered row of chart labels with minimum total weighted squared movement and a hard gap",
      dict(length=120, labels=[[30, 20, 1], [40, 20, 1], [112, 20, 1]], gap=4),
      {"status": "optimal", "centers": [23, 47, 110], "cost": 102})
def label_positions(length: float, labels: list[list[float]], gap: float = 0):
    length, gap = _decimal(length), _decimal(gap)
    require(length > 0 and gap >= 0 and 1 <= len(labels) <= 256 and all(len(row) == 3 for row in labels),
            "Use a positive axis length and ordered [preferred center, width, importance] labels")
    data = [list(map(_decimal, row)) for row in labels]
    require(all(w > 0 and priority > 0 for _, w, priority in data), "Widths and importance must be positive")
    needed = sum(w for _, w, _ in data)+(len(data)-1)*gap
    if needed > length:
        return dict(status="infeasible", minimum_length=float(needed), missing=float(needed-length))
    # Subtract each center's position in a flush-left row. The free space
    # before successive labels is nondecreasing and bounded by total slack.
    bases, blocks, cursor = [], [], 0
    for desired, w, priority in data:
        base = cursor+w/2
        bases.append(base)
        cursor += w+gap
        blocks.append((priority*(desired-base), priority, 1))
        while len(blocks) >= 2 and blocks[-2][0]*blocks[-1][1] > blocks[-1][0]*blocks[-2][1]:
            x, y, n = blocks.pop()
            u, v, m = blocks.pop()
            blocks.append((x+u, y+v, n+m))
    slack = [max(0, min(length-needed, x/w)) for x, w, n in blocks for _ in range(n)]
    centers = [a+b for a, b in zip(bases, slack)]
    delta = [value-row[0] for value, row in zip(centers, data)]
    return dict(status="optimal", centers=list(map(float, centers)), shifts=list(map(float, delta)),
                cost=float(sum(row[2]*d*d for row, d in zip(data, delta))), minimum_length=float(needed))
