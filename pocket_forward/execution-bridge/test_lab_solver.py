"""Independent small-instance checks for the offline planning tools."""
from fractions import Fraction
from itertools import combinations, product
import math
import random
import unittest

from pocket_executor import Executor
from lab_core import Refused, TOOLS


def setUpModule():
    Executor()
    global solver
    import lab_solver as solver


def reference_two_items(cost, linear, bounds):
    """2D geometric oracle. Minimize on each line, at corners and in the interior."""
    (p, q), (_, r) = cost
    c, d = linear
    det = p*r-q*q
    points = [((q*d-r*c)/det, (q*c-p*d)/det)]
    for a, b, t in bounds:
        if not (a or b):
            continue
        # Travel along the boundary in direction (b,-a).
        x, y = (t/a, 0) if a else (0, t/b)
        slope = b*(p*x+q*y+c)-a*(q*x+r*y+d)
        curve = p*b*b-2*a*b*q+r*a*a
        points.append((x-b*slope/curve, y+a*slope/curve))
    for (a, b, t), (u, v, s) in combinations(bounds, 2):
        det = a*v-u*b
        if det:
            points.append(((t*v-b*s)/det, (a*s-t*u)/det))
    candidates = [(.5*(p*x*x+2*q*x*y+r*y*y)+c*x+d*y, x, y) for x, y in points
                  if all(a*x+b*y <= t+1e-8 for a, b, t in bounds)]
    return min(candidates) if candidates else None


class SolverTests(unittest.TestCase):
    def test_finite_domains(self):
        rng = random.Random(3452)
        for _ in range(100):
            starts = [rng.sample([0, 10, 30, 1440, 1490], 3) for i in range(3)]
            lengths = [rng.randint(1, 25) for i in range(3)]
            rules = []
            for _ in range(4):
                relation = rng.choice(("apart", "before", "within", "different_start", "same_day", "different_day"))
                gap = rng.choice((0, 10, 20)) if relation in ("apart", "before", "within") else 0
                rules.append([relation, *rng.sample(range(3), 2), gap])
            def valid(times, rule):
                kind, i, j, gap = rule
                a, b = times[i], times[j]
                if kind == "apart":
                    return max(a, b) >= min(a+lengths[i], b+lengths[j])+gap
                if kind == "before":
                    return a+lengths[i]+gap <= b
                if kind == "within":
                    return abs(a-b) <= gap
                if kind == "different_start":
                    return a != b
                return (a < 1440) == (b < 1440) if kind == "same_day" else (a < 1440) != (b < 1440)
            def brute(rows):
                return {t for t in product(*starts) if all(valid(t, rule) for rule in rows)}
            result = solver.time_slots(starts, lengths, rules, max_solutions=32)
            expected = brute(rules)
            self.assertTrue(result["complete"])
            self.assertEqual(set(map(tuple, result["solutions"])), expected)
            if not expected:
                self.assertEqual(result["status"], "infeasible")
                self.assertTrue(result["irreducible"])
                core = [rules[i] for i in result["conflict_rules"]]
                self.assertFalse(brute(core))
                for i in range(len(core)):
                    self.assertTrue(brute(core[:i]+core[i+1:]))
        partial = solver.time_slots([[1, 2], [1, 2]], [1, 1], [], max_solutions=1)
        self.assertFalse(partial["complete"])
        self.assertEqual(len(partial["solutions"]), 1)
        self.assertEqual(solver.time_slots([[1, 2]], [1], [], node_limit=1)["status"], "unknown")

    def test_roster_exhaustive(self):
        rng = random.Random(661)
        for _ in range(60):
            shifts = [[v, v+rng.randrange(1, 5), rng.choice([1, 1, 2])] for v in rng.sample(range(18), 4)]
            prices = [[rng.randrange(-1, 7) for _ in range(3)] for i in shifts]
            limits = [[rng.randint(0, 2), rng.randint(5, 10)] for _ in range(3)]
            rest = rng.randrange(4)
            choices = [list(combinations([w for w in range(3) if prices[i][w] >= 0], req))
                       for i, (a, b, req) in enumerate(shifts)]
            def assess(teams):
                for w, (lo, hi) in enumerate(limits):
                    work = sorted(shifts[i] for i, team in enumerate(teams) if w in team)
                    if not lo <= sum(t-s for s, t, k in work) <= hi:
                        return math.inf
                    if any(a[1]+rest > b[0] for a, b in zip(work, work[1:])):
                        return math.inf
                return sum(prices[i][w] for i, team in enumerate(teams) for w in team)
            best = min(map(assess, product(*choices)), default=math.inf)
            result = solver.shift_roster(shifts, prices, limits, rest)
            if best == math.inf:
                self.assertEqual(result["status"], "infeasible")
            else:
                self.assertEqual(best, result["cost"])
                self.assertEqual(best, assess(result["teams"]))
                self.assertEqual(result["status"], "optimal")
        limited = solver.shift_roster([[0, 1, 1], [2, 4, 1]], [[1], [2]], [[0, 8]], search_limit=1)
        self.assertEqual(limited["status"], "unknown")

    def test_coverage_exhaustive(self):
        rng = random.Random(8901)
        for _ in range(55):
            demand = [rng.randrange(8) for _ in range(3)]
            templates = [[rng.randrange(6), rng.randrange(4), rng.randrange(3), rng.randrange(4), rng.randrange(1, 3)]
                         for i in range(4)]
            plans = []
            for counts in product(*(range(t[1]+1) for t in templates)):
                if all(sum(n*t[j+2] for n, t in zip(counts, templates)) >= d for j, d in enumerate(demand)):
                    plans.append((sum(n*t[0] for n, t in zip(counts, templates)), sum(counts), counts))
            actual = solver.coverage(demand, templates)
            if not plans:
                self.assertEqual(actual["status"], "infeasible")
            else:
                self.assertEqual((actual["cost"], actual["units"], tuple(actual["counts"])), min(plans))

    def test_lots_exhaustive(self):
        rng = random.Random(8913)
        for _ in range(80):
            periods = [[rng.randrange(4), rng.randrange(5), rng.randrange(5), rng.randrange(7), rng.randrange(3)]
                       for _ in range(4)]
            initial, target = rng.randrange(4), rng.randrange(4)
            def assess(plan):
                cost, stock = 0, initial
                for q, (d, cap, unit, fee, hold) in zip(plan, periods):
                    stock += q-d
                    if not 0 <= stock <= 3:
                        return math.inf
                    cost += q*unit+bool(q)*fee+stock*hold
                return cost if stock == target else math.inf
            best = min(map(assess, product(*(range(row[1]+1) for row in periods))))
            actual = solver.lot_plan(periods, 3, initial, target)
            if best == math.inf:
                self.assertEqual(actual["status"], "infeasible")
            else:
                self.assertEqual(best, actual["cost"])
                self.assertEqual(best, assess(actual["production"]))

    def _verify_certificate(self, result, eq, upper):
        self.assertEqual(result["status"], "infeasible")
        cert = result["certificate"]
        weights = list(map(Fraction, cert["equalities"]+cert["at_most"]))
        self.assertEqual(len(weights), len(eq+upper))
        self.assertTrue(all(w >= 0 for w in weights[len(eq):]))
        sums = [sum(w*Fraction(str(a)) for a, w in zip(column, weights)) for column in zip(*(eq+upper))]
        self.assertEqual(sums, [0]*(len(sums)-1)+[-1])

    def test_quadratic_random_geometric_reference(self):
        rng = random.Random(781)
        for _ in range(100):
            p, q = rng.randint(1, 6), rng.randint(-3, 3)
            r = rng.randint(1, 6)+q*q
            cost = [[p, q], [q, r]]
            c = [rng.randint(-20, 10) for j in range(2)]
            bounds = [[rng.randint(-2, 2), rng.randint(-2, 2), rng.randint(-5, 12)] for j in range(4)]
            bounds.extend([[-1, 0, 0], [0, -1, 0]])
            expected = reference_two_items(cost, c, bounds)
            result = solver.quadratic(cost, c, [], bounds)
            if not expected:
                self._verify_certificate(result, [], bounds)
            else:
                self.assertTrue(result["feasible"])
                self.assertAlmostEqual(expected[0], result["objective"])
                self.assertAlmostEqual(expected[1], result["solution"][0])
                self.assertAlmostEqual(expected[2], result["solution"][1])
                self.assertTrue(all(z >= 0 for z in result["at_most_prices"]+result["slack"]))

    def test_quadratic_equalities_and_degeneracy(self):
        cost, c = [[3, 1], [1, 2]], [-1, 0]
        for eq, upper in (([[1, 1, 2], [2, 2, 7]], []),
                          ([[1, 1, 2], [2, 2, 4]], [[1, 0, .1], [0, 1, .2]]),
                          ([], [[0, 0, -1]]), ([[0, 0, 1]], []),
                          ([], [[-1, 0, 0], [0, -1, 0], [1, 1, -.000001]])):
            self._verify_certificate(solver.quadratic(cost, c, eq, upper), eq, upper)
        optimum = solver.quadratic(cost, c, [[1, 1, 3], [2, 2, 6]], [[1, 0, 1], [2, 0, 2]])
        self.assertEqual(optimum["exact_solution"], ["1", "2"])
        self.assertEqual(optimum["active_at_most"], [0, 1])
        self.assertEqual(solver.quadratic([[3]], [-1], [], [])["exact_solution"], ["1/3"])
        self.assertEqual(solver.quadratic([[.000001]], [-1], [], [])["exact_solution"], ["1000000"])
        for n in range(1, 7):
            q = [[2 if i == j else 0 for i in range(n)] for j in range(n)]
            result = solver.quadratic(q, [0]*n, [[1]*n+[1]], [])
            self.assertEqual(list(map(Fraction, result["exact_solution"])), [Fraction(1, n)]*n)

    def test_guides_against_integer_enumeration(self):
        rng = random.Random(175)
        for _ in range(100):
            bounds = [[0, 4]]*3
            gaps = [[*rng.sample(range(3), 2), *sorted(rng.sample(range(-4, 5), 2))] for _ in range(4)]
            edits = [[1, rng.randrange(-2, 6)], [0, rng.randrange(-2, 6)]]
            choices = [x for x in product(range(5), repeat=3) if all(lo <= x[j]-x[i] <= hi for i, j, lo, hi in gaps)]
            result = solver.layout_guides(bounds, gaps, edits)
            if not choices:
                self.assertLess(result["contradiction"], 0)
                cycle = result["conflict_cycle"]
                self.assertTrue(all(a["target"] == b["source"] for a, b in zip(cycle, cycle[1:]+cycle[:1])))
            else:
                self.assertEqual(result["ranges"], [[min(col), max(col)] for col in zip(*choices)])
                score = lambda x: [abs(x[i]-v) for i, v in edits]
                self.assertEqual(score(result["positions"]), min(map(score, choices)))
                self.assertIn(tuple(result["positions"]), choices)

    def test_layout_objectives_against_independent_qp(self):
        rng = random.Random(32984)
        for _ in range(20):
            labels = [[rng.randrange(-5, 35), rng.randint(1, 6), rng.randint(1, 5)] for _ in range(3)]
            q = [[2*labels[i][-1] if i == j else 0 for j in range(3)] for i in range(3)]
            c = [-2*w*x for x, d, w in labels]
            gaps = [[-1, 0, 0, -labels[0][1]/2], [0, 0, 1, 30-labels[-1][1]/2]]
            gaps.extend([[1, -1, 0, -(labels[0][1]+labels[1][1])/2-2],
                         [0, 1, -1, -(labels[1][1]+labels[2][1])/2-2]])
            answer = solver.label_positions(30, labels, 2)
            self.assertEqual(answer["centers"], solver.quadratic(q, c, [], gaps)["solution"])
            cols = [[1, rng.randint(2, 8), 9, w] for x, d, w in labels]
            width = rng.randint(5, 29)
            c = [-2*w*x for _, x, _, w in cols]
            bounds = [[s*int(i == j) for j in range(3)]+[9 if s == 1 else -1] for i in range(3) for s in (1, -1)]
            result = solver.flex_row(width, cols, 1)
            self.assertEqual(result["widths"], solver.quadratic(q, c, [[1, 1, 1, width-2]], bounds)["solution"])
        self.assertEqual(solver.flex_row(5, [[5, 5, 5, 2]])["widths"], [5])
        self.assertEqual(solver.flex_row(3, [[5, 5, 5, 2]])["missing"], 2)
        self.assertEqual(solver.label_positions(7, [[0, 4, 1], [4, 4, 1]])["missing"], 1)

    def test_invalid_inputs(self):
        for key, update in (("time_slots", {"rules": [["after", 0, 1, 0]]}),
                            ("time_slots", {"rules": [["apart", True, 1, 0]]}),
                            ("time_slots", {"starts": [[30, 30], [1], [3]]}),
                            ("shift_roster", {"rest_min": -1}),
                            ("shift_roster", {"worker_limits": [[30, 10]]}),
                            ("lot_plan", {"storage": 201}), ("coverage", {"templates": [[1, 4, 0, 0, 0]]}),
                            ("layout_guides", {"edits": [[0, 0], [0, 1]]}),
                            ("label_positions", {"labels": [[.5, 3, 0]]}),
                            ("flex_row", {"gap": math.nan}),
                            ("quadratic", {"linear": [1e-7, 0]}),
                            ("quadratic", {"linear": [math.inf, 1]}),
                            ("quadratic", {"quadratic": [[1, 1], [1, 1]]}),
                            ("quadratic", {"quadratic": [[1, 2], [2, 1]]}),
                            ("quadratic", {"quadratic": [[1, 2], [1, 1]]}),
                            ("quadratic", {"at_most": [[1, 2]]})):
            op = TOOLS["solver."+key]
            with self.assertRaises(Refused, msg=str(update)):
                op.execute(op.validate({**op.example, **update}), None)
