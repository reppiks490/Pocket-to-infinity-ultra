"""Same comparison counts are not proof of the same evidence inputs."""
import unittest,copy
import receipt_compare as m
import receipt_compare_binding as b
from test_receipt_compare import BASE,row
class ComparisonBinding(unittest.TestCase):
    def test_equal_comparison_different_group_or_run_requires_new_binding(self):
        a=[row(run_id="3"*32,receipt_group="4"*64)]
        c=[row(run_id="5"*32,receipt_group="6"*64)]
        self.assertEqual(m.compare(BASE,a,artifact_mode="exact"),m.compare(BASE,c,artifact_mode="exact"))
        r=b.capture(BASE,a,artifact_mode="exact")
        self.assertEqual(b.verify(r,BASE,a,artifact_mode="exact")["status"],"REPLAY_MATCHED")
        self.assertEqual(b.verify(r,BASE,c,artifact_mode="exact")["reason"],"CONTEXT_CHANGED")
    def test_exact_order_and_tampered_result_refusal(self):
        a=[row(run_id="3"*32,receipt_group="4"*64),row(run_id="5"*32,receipt_group="6"*64)]
        r=b.capture(BASE,a,artifact_mode="exact")
        self.assertEqual(b.verify(r,BASE,a[::-1],artifact_mode="exact")["status"],"REFUSED")
        bad=copy.deepcopy(r);bad["result"]["matching_distinct_group_labels"]=9
        self.assertEqual(b.verify(bad,BASE,a,artifact_mode="exact")["status"],"REFUSED")
        self.assertFalse(b.verify(r,BASE,a,artifact_mode="exact")["execution_authorized"])
    def test_malformed_row_not_captured_but_valid_conflict_is(self):
        with self.assertRaises(ValueError):b.capture(BASE,[{}],artifact_mode="exact")
        a=[row(run_id="3"*32,receipt_group="4"*64),row(run_id="3"*32,receipt_group="5"*64)]
        r=b.capture(BASE,a,artifact_mode="exact")
        self.assertEqual(r["result"]["conflicting_run_labels"],1)
        self.assertEqual(b.verify(r,BASE,a,artifact_mode="exact")["status"],"REPLAY_MATCHED")
        self.assertFalse(r["source_authenticity_verified"])
