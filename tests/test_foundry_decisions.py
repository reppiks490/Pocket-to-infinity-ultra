"""Offline decision tools. All fixtures are synthetic."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pocket_foundry.decisions import TOOLS, capacity, compete, optimize, replay, schedule, simulate


class Decisions(unittest.TestCase):
    def test_examples_are_repeatable(self):
        self.assertEqual(len(TOOLS), 6)
        for name, (_, example, operation) in TOOLS.items():
            with self.subTest(name=name):
                data = deepcopy(example)
                result = operation(data)
                self.assertEqual(example, data)
                self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), operation(data))
                with self.assertRaises(ValueError):
                    operation(dict(data, undefined=True))

    def test_seats(self):
        event = {"capacity": 240, "booked": 184, "price": 12.99, "unit_cost": 3.50, "fixed_cost": 100}
        self.assertEqual(capacity(event)["available"], 56)
        self.assertEqual(capacity(dict(event, capacity=200))["available"], 16)
        sold = capacity(dict(event, capacity=180))
        self.assertEqual((sold["oversold"], sold["revenue"], sold["profit"]), (4, 2338.2, 1608.2))
        self.assertEqual(sold["break_even_units"], 11)
        self.assertIsNone(capacity(dict(event, price=1))["break_even_units"])
        for update in (dict(capacity=False), dict(price=0.002), dict(booked=-1), dict(price=float("inf"))):
            with self.assertRaises(ValueError):
                capacity(dict(event, **update))

    def test_constant_simulation(self):
        args = dict(capacity=40, price=5.25, fixed_cost=100, demand=[50, 50], unit_cost=[2, 2], trials=7)
        result = simulate(args)
        self.assertEqual(result["profit_quantiles"], {"p5": 30, "p50": 30, "p95": 30})
        self.assertEqual((result["loss_rate"], result["unmet_demand_rate"]), (0, 1))
        self.assertEqual(simulate(dict(args, fixed_cost=200))["loss_rate"], 1)
        for update in (dict(trials=50001), dict(unit_cost=[3, 1]), dict(demand=[1])):
            with self.assertRaises(ValueError):
                simulate(dict(args, **update))

    def test_digital_twin_order_and_idempotency(self):
        args = deepcopy(TOOLS["twin.replay"][1])
        sale = args["events"][0]
        refund = dict(sale, id="credit", at="2026-11-03T14:00:00-05:00", type="refund", quantity=4)
        result = replay(dict(args, events=[refund, sale, sale]))
        self.assertEqual(result["actual"]["duplicates"], 1)
        self.assertEqual(result["actual"]["state"]["booked"], 180)
        self.assertEqual(result["scenario"]["state"]["available"], 20)
        self.assertEqual(result["drift"]["available"], -40)
        for event in (dict(sale, quantity=35), dict(refund, at="2026-11-03"), dict(refund, quantity=999)):
            with self.assertRaises(ValueError):
                replay(dict(args, events=[sale, event]))

    def test_exhaustive_dependent_sets(self):
        rng = random.Random(123)
        for _ in range(20):
            rows = [dict(id=str(i), cost=rng.randrange(20), hours=rng.randrange(10), value=rng.randrange(12),
                         requires=[str(j) for j in range(i) if rng.random() < .25], mandatory=i == 1)
                    for i in range(7)]
            feasible = []
            for flags in product([False, True], repeat=len(rows)):
                if not flags[1] or any(not flags[int(dep)] for i, flag in enumerate(flags)
                                       if flag for dep in rows[i]["requires"]):
                    continue
                value, cost, hours = (sum(row[k] for row, flag in zip(rows, flags) if flag)
                                      for k in ("value", "cost", "hours"))
                if value >= 5 and cost <= 40 and hours <= 15:
                    feasible.append((value, -cost, -hours))
            res = optimize(dict(features=rows, budget=40, hours=15, min_value=5))
            self.assertEqual(res["feasible"], len(feasible))
            if feasible:
                winner = res["winner"]
                self.assertEqual((winner["value"], -winner["cost"], -winner["hours"]), max(feasible))
            else:
                self.assertIsNone(res["winner"])

    def test_competing_policies(self):
        args = deepcopy(TOOLS["team.compete"][1])
        result = compete(args)
        self.assertEqual(result["distinct_proposals"], 3)
        self.assertEqual({k: v["selected"][-1] for k, v in result["proposals"].items()},
                         dict(impact="studio", economy="discovery", speed="memory"))
        self.assertTrue(all(p["verified"] for p in result["proposals"].values()))
        self.assertEqual(compete(dict(args, budget=1))["status"], "infeasible")
        args["features"][0]["requires"] = ["studio"]
        with self.assertRaisesRegex(ValueError, "Circular"):
            compete(args)

    def test_schedule(self):
        jobs = [{"id": "A", "duration": 4, "resource": "mill"},
                {"id": "B", "duration": 2, "resource": "mill", "deadline": 2},
                {"id": "C", "duration": 3, "resource": "paint", "requires": ["A", "B"], "deadline": 7}]
        result = schedule(dict(tasks=jobs, horizon=8))
        self.assertEqual(result["duration"], 9)
        self.assertEqual(result["timeline"][1]["resource_wait"], 2)
        self.assertEqual(result["missed_deadlines"], [{"id": "C", "late_by": 2}])
        self.assertEqual(result["horizon_overrun"], 1)
        self.assertTrue(schedule(dict(tasks=jobs, resources={"mill": 2, "paint": 1}))["meets_constraints"])
        with self.assertRaisesRegex(ValueError, "Unknown resource"):
            schedule(dict(tasks=jobs, resources={"mill": 1}))
        jobs[0]["requires"] = ["D"]
        with self.assertRaisesRegex(ValueError, "Unknown prerequisite"):
            schedule(dict(tasks=jobs))


if __name__ == "__main__":
    unittest.main()
