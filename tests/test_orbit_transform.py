"""Compose the latest typed-table workers through Pocket's reviewed planner."""
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit import recipes
from orbit.catalog import Catalog
from orbit.flow import Runner
from ultra.common import Refusal


class TypedTableReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=Catalog()

    def setUp(self):
        self.runner=Runner(self.catalog)

    def test_six_typed_transforms_compose_and_replay(self):
        flow=json.loads((ROOT/"examples/orbit-transform.json").read_text())
        plan=self.runner.plan(flow)
        self.assertEqual({s["route"] for s in plan["steps"]},{
            "table.filter_conditions","table.sort_stable","table.derive_numeric",
            "table.group_running_sum","table.group_rolling_summary","table.key_quality"})
        result=self.runner.run(flow,plan["plan_sha256"],"typed-table-review")
        self.assertEqual(result["status"],"EXECUTED")
        values=result["result"]
        self.assertTrue(values["quality"]["valid"])
        self.assertEqual(values["filtered"]["source_indices"],[0,3,5])
        self.assertEqual([r[0] for r in values["ordered"]["table"]["rows"]],[4,1,6])
        self.assertEqual(values["derived"]["zero_denominators"],1)
        self.assertEqual([r[-1] for r in values["running"]["table"]["rows"]],[None,2.0,4.0])
        self.assertEqual([r[-1] for r in values["rolling"]["table"]["rows"]],[None,2.0,2.0])
        replay=self.runner.run(flow,plan["plan_sha256"],"typed-table-review")
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["result_sha256"],result["result_sha256"])

    def test_transform_contracts_match_executed_sample_fields(self):
        expected={
            "table.filter_conditions":{"table","row_count","source_indices"},
            "table.sort_stable":{"table","row_count","source_indices"},
            "table.derive_numeric":{"table","row_count","missing_inputs","zero_denominators"},
            "table.group_running_sum":{"table","row_count","group_count"},
            "table.group_rolling_summary":{"table","row_count","group_count"},
            "table.key_quality":{"rows","distinct_complete_keys","missing_key_indices",
                                  "duplicate_groups","missing_required","missing_counts","valid"}}
        for route,fields in expected.items():
            self.assertEqual(set(self.catalog.samples[route]),fields,route)
            self.assertEqual(set(self.catalog.entries[route]["outputs"]),fields,route)

    def test_division_refusal_does_not_return_partial_result(self):
        inputs=json.loads((ROOT/"examples/orbit-inputs.json").read_text())["typed_table_review"]
        inputs["zero_division"]="refuse"
        flow=recipes.prepare("typed_table_review",inputs)
        plan=self.runner.plan(flow)
        result=self.runner.run(flow,plan["plan_sha256"],"typed-table-refusal")
        self.assertEqual(result["status"],"STEP_REFUSED")
        self.assertEqual(result["failed_step"],"derive")
        self.assertNotIn("result",result)

    def test_recipe_bounds_and_operation_enums(self):
        inputs=json.loads((ROOT/"examples/orbit-inputs.json").read_text())["typed_table_review"]
        for changes in ({"window":0},{"min_periods":3},{"op":"power"},
                        {"statistic":"median"},{"conditions":[]}):
            with self.subTest(changes=changes),self.assertRaises(Refusal):
                recipes.prepare("typed_table_review",dict(inputs,**changes))


if __name__=="__main__":
    unittest.main()
