"""Endpoint equality must not hide observed directional contract breakage."""
import unittest
import schema_history as h
def field(required=True,nullable=False):return {"kind":"integer","required":required,"nullable":nullable}
def contract(req,res):return {"request":req,"result":res}
S0=contract({"x":field()},{"x":field()})
S1=contract({"x":field(),"y":field()},{"x":field()})
class SchemaHistory(unittest.TestCase):
    def test_restored_endpoint_preserves_intermediate_breakage(self):
        r=h.compare_history([(S0,"a"*40),(S1,"b"*40),(S0,"c"*40)])
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
        self.assertTrue(r["endpoint_schema_restored_with_breakage"])
        self.assertEqual(r["breaking_request_transitions"],2)
        self.assertEqual(r["breaking_result_transitions"],0)
        self.assertFalse(r["chronology_authenticated"])
    def test_result_direction_and_clean_identical_schema(self):
        changed=contract({"x":field()},{"x":field(),"y":field()})
        r=h.compare_history([(S0,"a"*40),(changed,"b"*40)])
        self.assertEqual(r["breaking_request_transitions"],0)
        self.assertEqual(r["breaking_result_transitions"],1)
        r=h.compare_history([(S0,"a"*40),(S0,"b"*40)])
        self.assertEqual(r["status"],"SYNTHETIC_HISTORY_CHECKED")
        self.assertFalse(r["endpoint_schema_restored_with_breakage"])
        self.assertFalse(r["invocation_authorized"])
    def test_invalid_stage_refuses_whole_history(self):
        for stages in ([],[(S0,"a"*40)],[(S0,"a"*40),(S0,"bad")],[(S0,"a"*40),({"request":{},"result":{}}, "c"*40)]):
            with self.assertRaises(ValueError):h.compare_history(stages)
