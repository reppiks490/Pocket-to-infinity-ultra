"""Task-level checks of numerical intent, column selection and authorization."""
import unittest
from types import SimpleNamespace

from local_analytics import compose_analytics
from pocket_executor import Executor
from task_intelligence import run_task


def no_network(*args):
    raise AssertionError("No remote dispatch is expected")


class LocalAnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executor = Executor(http=no_network)

    def ask(self, goal, inputs, mode="execute", **options):
        request = dict(goal=goal, inputs=inputs, execute_authorized=True, **options)
        return run_task(self.executor, request, mode, local_delivery=True)

    def completed(self, goal, inputs, route):
        result = self.ask(goal, inputs)
        self.assertEqual(result["status"], "TASK_EXECUTED", result)
        self.assertTrue(all(r["hash_verified"] for r in result["receipts"]))
        self.assertTrue(all(s["kind"] == "local_compute" for s in result["steps"]))
        self.assertEqual(result["steps"][-1]["route"], route)
        return result["artifact"]["value"]

    def stopped(self, goal, inputs):
        result = self.ask(goal, inputs)
        self.assertEqual(result["status"], "TASK_BLOCKED", result)
        self.assertFalse(result["attempted"])
        self.assertTrue(result["missing_inputs"])
        self.assertFalse(result["receipts"])

    def test_paired_samples(self):
        samples = {"values": [30, 80, 20], "weights": [1, 3, 0]}
        for prompt in ("Find the weighted mean", "Compute a weighted-average price",
                       "Average these observations using the weights"):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.completed(prompt, samples, "math.weighted_mean"), {"mean": 67.5})
        nested = {"data": samples, "checks": [{"step": "weighted_mean", "path": "/mean", "equals": 67.5}]}
        self.assertEqual(self.ask("Weighted arithmetic average", nested)["checks"][0]["status"], "PASS")

    def test_no_implicit_unweighted_fallback(self):
        for bad in (None, [], [2], [True, 3], [2, -1], [0, 0], ["3", "4"]):
            with self.subTest(weights=bad):
                self.stopped("Compute the weighted mean", {"values": [7, 10], "weights": bad})
        self.stopped("Please compute a weighted average", {"values": [7, 10]})
        for prompt in ("Weighted median", "Weighted moving average", "Compute a weighted average per site",
                       "Simple mean", "Compute a weighted sum", "Weighted average and median"):
            with self.subTest(prompt=prompt):
                self.stopped(prompt, {"values": [7, 10], "weights": [2, 1]})

    def test_weighted_csv(self):
        data = {"csv": 'Lab,Flow rate,Hours\n"S, 1",11,4\nNorth,16,6'}
        result = self.ask("What is the average flow rate weighted by hours?", data)
        self.assertEqual(result["artifact"]["value"], {"mean": 14})
        self.assertEqual([s["route"] for s in result["steps"]],
                         ["data.csv_parse", "data.cast_columns", "data.columnarize", "math.weighted_mean"])
        self.assertEqual(result["steps"][-1]["depends_on"], ["columnarize"])
        self.assertEqual(self.completed("Weighted mean of flow rate", dict(data, weight="Hours"),
                                        "math.weighted_mean")["mean"], 14)

    def test_grouped_weighted_rows(self):
        data = {"rows": [{"type": "A", "cost": 3, "units": 4}, {"type": "B", "cost": 10, "units": 2},
                         {"type": "A", "cost": 5, "units": 1}]}
        for prompt in ("Average cost weighted by units per type", "Average cost by type weighted by units",
                       "Average cost for each type using units as weights"):
            with self.subTest(prompt=prompt):
                answer = self.completed(prompt, data, "data.group_weighted_summary")
                self.assertEqual([g["weighted_mean"] for g in answer["groups"]], [3.4, 10])
        self.stopped("Weighted average cost per type", data)
        self.stopped("Weighted mean cost per type", dict(data, weight="type"))
        self.stopped("Average cost weighted by units per type", dict(data, weight="cost"))
        data["rows"][1]["units"] = 0
        self.stopped("Average cost weighted by units per type", data)

    def test_grouped_totals_and_label_preservation(self):
        for prompt in ("What was the total distance for each route?", "Sum distance per route",
                       "How much was recorded on each route?", "Average distance by route"):
            with self.subTest(prompt=prompt):
                answer = self.completed(prompt, {"csv": '"Route","Distance"\n01,2.5\n1,4\n01,5.5'},
                                        "data.aggregate")
                self.assertEqual(answer["groups"], [
                    {"key": "01", "sum": 8, "count": 2, "mean": 4},
                    {"key": "1", "sum": 4, "count": 1, "mean": 4}])

    def test_disambiguation_and_csv_quoting(self):
        data = {"csv": 'Book Club,Hours,Visits\n"Art, East",2,4\n"Art, East",5,3\n'}
        self.stopped("Totals per book club", data)
        self.stopped("Sum cost by book club", data)
        self.stopped("Sum hours by location", data)
        self.stopped("Average hours and visits by book club", data)
        self.stopped("Total hours by book club and visits", data)
        self.stopped("Total hours by book club", dict(data, group="Visits"))
        self.stopped("Total hours by book club", dict(data, value="Visits"))
        result = self.completed("Totals per book club", dict(data, value="Visits"), "data.aggregate")
        self.assertEqual(result["groups"], [{"key": "Art, East", "count": 2, "sum": 7, "mean": 3.5}])

    def test_do_not_pick_a_different_measure_when_data_is_missing(self):
        data = {"rows": [{"Cost Center": "A", "Cost": 8, "Hours": 4},
                         {"Cost Center": "A", "Cost": 6, "Hours": None}]}
        self.stopped("Totals per cost center", data)
        self.stopped("Total hours per cost center", data)
        result = self.completed("Total cost per cost center", data, "data.aggregate")
        self.assertEqual(result["groups"][0]["sum"], 14)

    def test_count_and_median(self):
        table = {"rows": [{"Bay": "A", "Length": 6}, {"Bay": "A", "Length": 2},
                          {"Bay": "B", "Length": 99}]}
        counts = self.completed("Count records by bay", table, "data.group_count")
        self.assertEqual(counts["groups"], [{"value": "A", "count": 2}, {"value": "B", "count": 1}])
        answer = self.completed("Median length for each bay", table, "data.group_robust")
        self.assertEqual([row["median"] for row in answer["groups"]], [4, 99])

    def test_unsafe_assumptions(self):
        for data in ({"csv": "Unit,Pay,pay\nx,2,3"}, {"csv": "Unit,Pay,Pay\nx,2,3"},
                     {"csv": "Unit,Pay\n,20"}, {"csv": "Unit,Pay\nlab,019"},
                     {"csv": "Unit,Pay\nlab,11", "rows": []}, {"csv": "Unit,Pay\nx,3,5"},
                     {"csv": "Unit,Pay\nlab,30", "types": {"Pay": "string"}},
                     {"rows": [{"Unit": "x", "Pay": True}]},
                     {"rows": [{"Unit": "x", "Pay": 20}, {"Unit": "Y"}]}):
            with self.subTest(data=data):
                self.stopped("Total pay by unit", data)
        data = {"rows": [{"Unit": "X", "Pay": 13}]}
        for goal in ("Total pay by unit where pay > 50", "Highest average pay by unit",
                     "Running total pay per unit", "Total pay by unit in 2024"):
            self.stopped(goal, data)

    def test_sheet_calculation_and_changes(self):
        data = {"cells": {"C2": 4, "D2": 6, "E2": "=C2*D2"}}
        for prompt in ("Compute this worksheet", "Work out all formulas", "Evaluate cell E2",
                       "Calculate E2", "What is the value of E2?"):
            with self.subTest(prompt=prompt):
                outcome = self.completed(prompt, data, "sheet.calculate")
                self.assertEqual(outcome["values"]["E2"], 24)
        changed = self.completed("Recalculate my spreadsheet", dict(data, changes={"C2": 9}),
                                 "sheet.recalculate")
        self.assertEqual(changed["values"]["E2"], 54)
        self.stopped("Calculate cell E3", data)
        self.stopped("Compute the spreadsheet", {"cells": {"A2": 8, "B2": 4}})
        self.stopped("Calculate cells", dict(data, extra="unexpected"))

    def test_permissions_and_plans(self):
        req = {"csv": "Store,Sales\nA,1\nA,5"}
        result = self.ask("Sum sales per store", req, mode="plan")
        self.assertEqual(result["status"], "TASK_PLANNED")
        self.assertFalse(result["attempted"])
        self.assertNotIn("Store,Sales", str(result))
        for permissions in ({"allow_local_compute": False}, {"approved_routes": ["data.aggregate"]}):
            blocked = self.ask("Sum sales per store", req, permissions=permissions)
            self.assertFalse(blocked["attempted"])
            self.assertTrue(blocked["permission_gates"])
        denied = self.ask("Weighted average", {"values": [1], "weights": [1]}, permissions={"approved_routes": []})
        self.assertFalse(denied["attempted"])
        self.assertIn("approved_routes.math.weighted_mean", denied["permission_gates"])

    def test_unrelated_intents_pass_through(self):
        for goal, data in (
                ("Compute a time weighted return", {"values": [3]}),
                ("Summarize the values", {"values": [2, 4]}),
                ("Analyze a CSV", {"csv": "x\n1"}),
                ("Build a dashboard of total visits by site", {"rows": []}),
                ("Create an Excel spreadsheet", {"csv": "a\n3"}),
                ("Inspect cell dependencies", {"cells": {"A1": "=1"}}),
                ("Calculate formula dependencies", {"cells": {"A1": "=1"}}),
                ("Run spreadsheet scenarios", {"cells": {"A1": "=1"}}),
                ("Calculate a goal seek target for my spreadsheet", {"cells": {"A1": "=1"}})):
            with self.subTest(goal=goal):
                plan = SimpleNamespace(goal=goal.lower(), words=set(goal.lower().split()), out={})
                self.assertFalse(compose_analytics(plan, data))
                self.assertEqual(plan.out, {})


if __name__ == "__main__":
    unittest.main()
