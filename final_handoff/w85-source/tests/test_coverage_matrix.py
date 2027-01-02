"""Proof of aggregate arithmetic and nonpromotion on explicitly synthetic rows."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import coverage_matrix as m

def row(idx,name,state,receipt=None,kind="local"):
    return {"id":idx,"kind":kind,"name":name,"state":state,"receipt_group":receipt}

ROWS=[row(1,"one","synthetic_task_label","a"*64),
      row(2,"two","synthetic_task_label","a"*64),
      row(3,"two","startup_label","a"*64,kind="remote"),
      row(4,"only declared","host_declaration"),
      row(5,"reference","reference",kind="ref")]

class Coverage(unittest.TestCase):
    def test_grouped_receipts_not_counted_as_independent_executions(self):
        r=m.report(ROWS,"a"*40)
        self.assertEqual(r["rows"],5)
        self.assertEqual(r["distinct_exact_names"],4)
        self.assertEqual(r["distinct_kind_name_identities"],5)
        self.assertEqual(r["states"]["synthetic_task_label"]["rows"],2)
        self.assertEqual(r["states"]["synthetic_task_label"]["distinct_receipt_groups"],1)
        self.assertEqual(r["distinct_receipt_groups"],1)
        self.assertEqual(r["cross_state_receipt_groups"],1)
        self.assertEqual(r["rows_without_receipt_group"],2)
        self.assertIsNone(r["independent_execution_verified"])
        self.assertFalse(r["promotion_authorized"])
    def test_version_delta_separates_added_removed_identity_and_evidence(self):
        after=[row(1,"changed","synthetic_task_label","a"*64),
               row(2,"two","blocked"),row(3,"two","startup_label","a"*64,kind="remote"),
               row(5,"reference","reference",kind="ref"),row(6,"new","missing_evidence")]
        r=m.compare(ROWS,after,"a"*40,"b"*40)
        self.assertEqual(r["identity_delta"],{"added_ids":1,"removed_ids":1,
                         "reassigned_ids":1,"same_identity_changed_evidence_ids":1,"unchanged_ids":2})
        self.assertFalse(r["promotion_authorized"])
    def test_conflicting_id_and_malformed_hash_refuse(self):
        for bad in [ROWS+[row(1,"conflict","blocked")], [row(True,"a","reference")],
                    [row(1,"a","synthetic_task_label","not hash")],
                    [row(1,"a","invented_state")]]:
            with self.subTest(bad=len(bad)),self.assertRaises(ValueError):
                m.report(bad,"a"*40)
    def test_order_invariance_and_source_binding(self):
        a=m.report(ROWS,"a"*40);b=m.report(ROWS[::-1],"a"*40)
        self.assertEqual(a,b)
        self.assertNotEqual(a["source_bound_sha256"],m.report(ROWS,"b"*40)["source_bound_sha256"])
    def test_empty_is_explicit_not_verified(self):
        r=m.report([],"a"*40)
        self.assertEqual(r["status"],"EMPTY")
        self.assertIsNone(r["independent_execution_verified"])
    def test_unknown_aggregate_not_laundered(self):
        r=m.owner_claim_matrix(2333,{"synthetic_task_label":189,"startup_label":155,
             "bound_declaration":1000,"host_declaration":921,"public_api_declaration":60,
             "missing_evidence":8},{"synthetic_task_label":73,"startup_label":24}, "1"*40)
        self.assertEqual(r["status"],"CLAIM_ARITHMETIC_RECONCILED")
        self.assertEqual(r["rows"],2333)
        self.assertEqual(r["distinct_receipt_groups"],None)
        self.assertEqual(r["receipt_group_overlap"],"UNKNOWN")
        self.assertFalse(r["promotion_authorized"])
        self.assertIsNone(r["independent_execution_verified"])
    def test_claim_mismatch_and_impossible_groups_refuse(self):
        for total,classes,groups in [(2,{"startup_label":1},{}),(1,{"startup_label":True},{}),(1,{"startup_label":1},{"startup_label":2})]:
            with self.assertRaises(ValueError):m.owner_claim_matrix(total,classes,groups,"1"*40)
