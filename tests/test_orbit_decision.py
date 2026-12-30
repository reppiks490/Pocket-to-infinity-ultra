"""Independent oracles for the offline decision models."""
from itertools import combinations, permutations, product
import json
import math
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orbit.decision import ROUTES


def model(name):
    return ROUTES["decision." + name]


def solve(name, **args):
    return model(name)["run"](args)


def example(name, **changes):
    return solve(name, **(model(name)["example"] | changes))


def subsets(n):
    return [set(r) for m in range(n+1) for r in combinations(range(n), m)]


class DecisionTests(unittest.TestCase):
    def test_all_examples_round_trip(self):
        types = {"array": list, "integer": int, "boolean": bool, "number": float}
        self.assertEqual(len(ROUTES), 12)
        for key, route in ROUTES.items():
            with self.subTest(route=key):
                data = route["example"]
                frozen = json.dumps(data)
                result = route["run"](data)
                self.assertEqual(route["inputs"].keys(), data.keys())
                self.assertEqual(route["outputs"].keys(), result.keys())
                for field, kind in route["outputs"].items():
                    self.assertIs(type(result[field]), types[kind])
                self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), route["run"](data))
                self.assertEqual(frozen, json.dumps(data))
                for bad in [None, [], {}, data | {"unexpected": 1}]:
                    with self.assertRaises(ValueError):
                        route["run"](bad)
                for field in data:
                    for bad in [None, False, [], {}, "12"]:
                        if bad == [] and field in ("requires", "excludes"):
                            continue
                        with self.assertRaises(ValueError):
                            route["run"](data | {field: bad})

    def test_bounds_and_semantic_refusals(self):
        invalid = [
            ("frontier", dict(directions=["min", "Min"])),
            ("frontier", dict(values=[[1, 2], [3]])),
            ("regret", dict(payoffs=[[1, True]])),
            ("regret", dict(payoffs=[[0]]*65)),
            ("information", dict(counts=[[0, 0], [0, 1]])),
            ("information", dict(counts=[[3], [-1]])),
            ("sensitivity", dict(weights=[1, 0])),
            ("sensitivity", dict(criterion=-1)),
            ("projects", dict(excludes=[[1, 1]])),
            ("projects", dict(requires=[[1, 0], [1, 0]])),
            ("projects", dict(costs=[1]*17)),
            ("matching", dict(allowed=[[2]])),
            ("rations", dict(weights=[0, 1, 1])),
            ("timeline", dict(windows=[[5, 5]], benefits=[1])),
            ("voting", dict(quota=0)),
            ("voting", dict(quota=9)),
            ("policy", dict(transitions=[[[100, 0], [0, 99]], [[3, 97], [100, 0]]])),
            ("policy", dict(horizon=33)),
            ("consensus", dict(ballots=[[1, 1]])),
            ("consensus", dict(ballots=[list(range(15))])),
            ("staffing", dict(arrivals=math.nan)),
            ("staffing", dict(deadline=math.inf)),
            ("staffing", dict(target=1.0)),
            ("staffing", dict(service=10**2000)),
        ]
        for route, changes in invalid:
            with self.subTest(route=route):
                with self.assertRaises(ValueError):
                    example(route, **changes)

    def test_structural_limits(self):
        match = solve("matching", allowed=[[1]*64]*64)
        self.assertEqual(match["size"], 64)
        self.assertEqual(match["essential_pairs"], [])
        vote = solve("voting", weights=[65]*32, quota=2000)
        self.assertEqual(vote["swings"], [31]*32)
        self.assertEqual(vote["shapley_shubik"], [1/32]*32)
        rank = list(range(14))
        tie = solve("consensus", ballots=[rank, rank[::-1]]*32)
        self.assertEqual(tie["tied_orders"], math.factorial(14))
        self.assertEqual(tie["ranking"], rank)
        proj = solve("projects", costs=[1]*16, benefits=[-5]*16, budget=16, requires=[], excludes=[])
        self.assertEqual(proj["feasible_count"], 65536)
        self.assertEqual(proj["inclusion_loss"], [5]*16)
        plan = solve("policy", rewards=[[1]*12]*12, transitions=[[[1]*11+[89]]*12]*12,
                     terminal=[2]*12, horizon=32)
        self.assertEqual(plan, dict(values=[34.0]*12, policy=[[0]*12]*32))
        regrets = solve("regret", payoffs=[[-1_000_000]*64, [1_000_000]*64]*32)
        layers = solve("frontier", values=regrets["regrets"], directions=["min"]*64)
        self.assertEqual(layers["frontier"], list(range(1,64,2)))
        bookings = solve("timeline", windows=[[i,i+1] for i in range(512)], benefits=[1]*512, gap=0)
        self.assertEqual(bookings["selected"], list(range(512)))

    def test_frontier_repeated_ties_and_separate_layers(self):
        result = example("frontier", values=[[3, 6], [3, 6], [2, 4], [4, 6], [5, 6]])
        self.assertEqual(result["layers"], [[0, 1, 2], [3], [4]])
        self.assertEqual(result["witness"], [None, None, None, 0, 0])
        self.assertEqual(example("frontier", values=[[0, 0]] * 64)["frontier"], list(range(64)))

    def test_regret_ties_and_composition(self):
        r = example("regret")
        self.assertEqual(r["optimal"], [1])
        self.assertEqual(r["value"], 6)
        layer = solve("frontier", values=r["regrets"], directions=["min", "min"])
        self.assertTrue(set(r["optimal"]) <= set(layer["frontier"]))
        t = solve("regret", payoffs=[[-1, -3], [-3, -1], [-4, -4]])
        self.assertEqual(t, dict(regrets=[[0, 2], [2, 0], [3, 3]], worst=[2, 2, 3],
                                 optimal=[0, 1], value=2))

    def test_experiment_vs_every_conditioned_decision(self):
        # Enumerate all policies mapping a pair of possible sample results to choices.
        for counts in [[[8, 2], [1, 9]], [[2, 2], [5, 5]], [[3, 0], [0, 2]]]:
            p = [[-1, -9], [-7, -1], [-4, -4]]
            result = solve("information", payoffs=p, counts=counts)
            total = sum(map(sum, counts))
            values = {(a, b): sum(p[a][i]*row[0] + p[b][i]*row[1]
                                    for i, row in enumerate(counts)) / total
                      for a, b in product(range(3), repeat=2)}
            prior = max(values[i, i] for i in range(3))
            self.assertEqual(result["payoff"], prior)
            self.assertAlmostEqual(result["signal_gain"], max(values.values())-prior)
            self.assertAlmostEqual(result["perfect_gain"], -1-prior)
            for action in product(*result["conditional"]):
                self.assertEqual(values[action], max(values.values()))
        self.assertEqual(example("information", counts=[[1], [1]])["signal_gain"], 0)

    def test_sensitivity_breakpoints(self):
        s = example("sensitivity")
        self.assertEqual(s["intervals"], [[2/3, 1], [1/3, 2/3], [0, 1/3]])
        s = example("sensitivity", values=[[0, 2], [2, 0], [1, 1], [0, 0]])
        self.assertEqual(s["intervals"], [[0, 0.5], [0.5, 1], [0.5, 0.5], None])
        self.assertEqual(s["leaders"], [0])
        rng = random.Random(357)
        for _ in range(20):
            values = [[rng.randrange(-5, 6) for _ in range(3)] for _ in range(6)]
            res = solve("sensitivity", values=values, weights=[2, 4, 3], criterion=1)
            for k in range(31):
                scores = [(30-k)*(2*x+3*z)+5*k*y for x,y,z in values]
                wins = [i for i, span in enumerate(res["intervals"]) if span and span[0]<=k/30<=span[1]]
                self.assertEqual(wins, [i for i, v in enumerate(scores) if v == max(scores)])

    def test_projects_forced_choices_and_dependencies(self):
        args = dict(costs=[1, 2, 3, 2, 1, 1], benefits=[-3, 9, 12, 4, 1, 2],
                    excludes=[[0, 2], [4, 5]], requires=[[1, 0], [3, 1], [4, 5], [5, 4]])
        for budget in range(11):
            r = solve("projects", **args, budget=budget)
            valid = []
            for group in subsets(6):
                if any({i, j} <= group for i, j in args["excludes"]):
                    continue
                if any(i in group and j not in group for i, j in args["requires"]):
                    continue
                if sum(args["costs"][i] for i in group) <= budget:
                    valid.append((sum(args["benefits"][i] for i in group), group))
            best = max(v for v,g in valid)
            self.assertIn((best, set(r["selected"])), valid)
            self.assertEqual(r["benefit"], best)
            self.assertEqual(r["feasible_count"], len(valid))
            for i in range(6):
                loss = min((best-v for v, g in valid if i in g), default=None)
                self.assertEqual(r["inclusion_loss"][i], loss)

    def test_all_three_by_three_bipartite_graphs(self):
        candidates = [set(zip(rows, cols)) for k in range(4)
                      for rows in combinations(range(3), k) for cols in permutations(range(3), k)]
        for bits in product([0, 1], repeat=9):
            edges = {(i//3, i%3) for i,v in enumerate(bits) if v}
            allowed = [list(bits[i:i+3]) for i in range(0,9,3)]
            r = solve("matching", allowed=allowed)
            feasible = [s for s in candidates if s <= edges]
            opt = max(map(len, feasible))
            winners = [s for s in feasible if len(s) == opt]
            self.assertIn(set(map(tuple, r["pairs"])), winners)
            self.assertEqual(set(map(tuple, r["essential_pairs"])), set.intersection(*winners))
            self.assertEqual(r["shortfall"], 3-opt)
            neighbors = {j for i,j in edges if i in r["deficient_rows"]}
            self.assertEqual(len(r["deficient_rows"])-len(neighbors), 3-opt)
            self.assertEqual(len(r["cover_rows"])+len(r["cover_columns"]), opt)
            self.assertTrue(all(i in r["cover_rows"] or j in r["cover_columns"] for i,j in edges))

    def test_rations_conservation_and_common_level(self):
        rng = random.Random(3119)
        for _ in range(100):
            demands = [rng.randint(0, 20) for _ in range(9)]
            weights = [rng.randint(1, 8) for _ in demands]
            supply = rng.randint(0, 160)
            r = solve("rations", demands=demands, weights=weights, supply=supply)
            self.assertAlmostEqual(sum(r["shares"]) + r["unallocated"], supply)
            self.assertEqual(r["unallocated"], max(0, supply - sum(demands)))
            ratio = max(x/w for x,w in zip(r["shares"], weights))
            for i, x in enumerate(r["shares"]):
                self.assertAlmostEqual(x, min(demands[i], ratio * weights[i]))
                self.assertEqual(x == demands[i], i in r["filled"])

    def test_timeline_against_all_subsets(self):
        rng = random.Random(1234)
        for _ in range(32):
            windows = [[s, s + rng.randint(1, 6)] for s in rng.sample(range(16), 8)]
            gains = [rng.randint(-3, 8) for _ in windows]
            gap = rng.randint(0, 2)
            r = solve("timeline", windows=windows, benefits=gains, gap=gap)
            feasible = [g for g in subsets(8)
                        if all(windows[i][1]+gap <= windows[j][0] or
                               windows[j][1]+gap <= windows[i][0] for i,j in combinations(g, 2))]
            self.assertIn(set(r["selected"]), feasible)
            self.assertEqual(r["benefit"], max(sum(gains[i] for i in g) for g in feasible))

    def test_weighted_power_against_permutations_and_subsets(self):
        for weights in [[1], [1, 4, 2, 3, 0], [5, 1, 1, 1, 1, 1]]:
            n = len(weights)
            for quota in range(1, sum(weights)+1):
                r = solve("voting", weights=weights, quota=quota)
                pivots = [0]*n
                for seq in permutations(range(n)):
                    remaining = quota
                    for i in seq:
                        remaining -= weights[i]
                        if remaining <= 0:
                            pivots[i] += 1
                            break
                self.assertEqual(r["shapley_shubik"], [p/math.factorial(n) for p in pivots])
                counts = [sum(1 for g in subsets(n) if i not in g and
                              0 < quota-sum(weights[j] for j in g) <= weights[i]) for i in range(n)]
                self.assertEqual(r["swings"], counts)
                self.assertEqual(r["banzhaf"], [c/sum(counts) for c in counts])

    def test_policy_against_all_adaptive_plans(self):
        a = model("policy")["example"] | dict(horizon=3)
        result = solve("policy", **a)
        def expected(plan, start):
            mass = [0.0, 0.0]
            mass[start] = 1.0
            score = 0
            for choices in plan:
                move = [0.0, 0.0]
                for i, action in enumerate(choices):
                    score += mass[i] * a["rewards"][i][action]
                    for j, pct in enumerate(a["transitions"][i][action]):
                        move[j] += mass[i] * pct/100
                mass = move
            return score + sum(m*v for m,v in zip(mass, a["terminal"]))
        for start in range(2):
            optimum = max(expected(plan, start) for plan in product(list(product(range(2),repeat=2)),repeat=3))
            self.assertAlmostEqual(result["values"][start], optimum)
            self.assertAlmostEqual(expected(result["policy"], start), optimum)

    def test_consensus_against_all_rankings(self):
        rng = random.Random(157)
        ballots = [rng.sample(range(6), 6) for _ in range(8)]
        r = solve("consensus", ballots=ballots)
        def distance(order):
            return sum(b.index(i)>b.index(j) for b in ballots for i,j in combinations(order,2))
        all_orders = [(distance(p), p) for p in permutations(range(6))]
        value, ranked = min(all_orders)
        self.assertEqual(r["ranking"], list(ranked))
        self.assertEqual(r["disagreements"], value)
        self.assertEqual(r["tied_orders"], sum(v == value for v,p in all_orders))
        self.assertEqual(example("consensus")["tied_orders"], 3)

    def test_staffing_against_stationary_probabilities(self):
        self.assertEqual(example("staffing", limit=2), dict(feasible=False, workers=0, levels=[]))
        r = example("staffing")
        self.assertEqual(r["workers"], 5)
        for row in r["levels"]:
            c = row["workers"]
            w = 2.5**c / (math.factorial(c)*(1-2.5/c))
            prob = w / (w + sum(2.5**k/math.factorial(k) for k in range(c)))
            self.assertAlmostEqual(row["probability_wait"], prob)
            self.assertAlmostEqual(row["service_level"], 1-prob*math.exp(-(6*c-15)*0.1))
        self.assertFalse(example("staffing", limit=4)["feasible"])
        r = example("staffing", arrivals=1, service=2, limit=1, deadline=0, target=0.5)
        self.assertEqual(r["workers"], 1)


if __name__ == "__main__":
    unittest.main()
