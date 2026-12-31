"""Order-independent exclusion of contradictory valid receipt labels."""
import itertools
import unittest
import receipt_compare as c
from test_receipt_compare import BASE,row

def compare(rows,mode="exact"):
    return c.compare(BASE,rows,artifact_mode=mode)

class ConflictLabels(unittest.TestCase):
    def test_conflicting_same_run_never_counts_matching_first(self):
        a=row(run_id="3"*32,receipt_group="4"*64)
        b=dict(a,result_sha256="9"*64)
        for order in ((a,b),(b,a)):
            r=compare(order)
            self.assertEqual(r["matching_distinct_group_labels"],0)
            self.assertEqual(r["conflicting_run_labels"],1)
            self.assertTrue(all(x["reason"]=="CONFLICTING_RUN_LABEL" for x in r["comparisons"]))

    def test_conflicting_group_different_runs_never_counts_first(self):
        a=row(run_id="3"*32,receipt_group="4"*64)
        b=dict(a,run_id="5"*32,source_head="9"*40)
        for order in ((a,b),(b,a)):
            r=compare(order)
            self.assertEqual(r["matching_distinct_group_labels"],0)
            self.assertEqual(r["conflicting_group_labels"],1)
            self.assertTrue(all(x["reason"]=="CONFLICTING_GROUP_LABEL" for x in r["comparisons"]))

    def test_nonconflicting_duplicate_and_semantic_group_variability(self):
        a=row(run_id="3"*32,receipt_group="4"*64)
        r=compare([a,a])
        self.assertEqual(r["matching_distinct_group_labels"],1)
        self.assertEqual(r["conflicting_run_labels"],0)
        self.assertEqual(r["comparisons"][1]["reason"],"DUPLICATE_RUN_ID")
        b=dict(a,run_id="5"*32,artifact_sha256="9"*64)
        r=compare([a,b],"semantic")
        self.assertEqual(r["matching_distinct_group_labels"],1)
        self.assertEqual(r["conflicting_group_labels"],0)
        r=compare([a,dict(a,artifact_sha256="9"*64)],"semantic")
        self.assertEqual(r["matching_distinct_group_labels"],0)
        self.assertEqual(r["conflicting_run_labels"],1)

    def test_invalid_row_cannot_poison_valid_label(self):
        a=row(run_id="3"*32,receipt_group="4"*64)
        b=dict(a,count=True)
        r=compare([b,a])
        self.assertEqual(r["matching_distinct_group_labels"],1)
        self.assertEqual(r["conflicting_run_labels"],0)
        self.assertEqual(r["comparisons"][0]["reason"],"INVALID_RECEIPT")

    def test_permutations_do_not_inflate_unaffected_label(self):
        a=row(run_id="3"*32,receipt_group="4"*64)
        b=dict(a,run_id="5"*32,platform="windows")
        z=row(run_id="6"*32,receipt_group="7"*64)
        for order in itertools.permutations([a,b,z]):
            r=compare(order)
            self.assertEqual(r["matching_distinct_group_labels"],1)
            self.assertEqual(r["conflicting_group_labels"],1)
            self.assertIsNone(r["independent_executions_verified"])
            self.assertFalse(r["invocation_authorized"])
