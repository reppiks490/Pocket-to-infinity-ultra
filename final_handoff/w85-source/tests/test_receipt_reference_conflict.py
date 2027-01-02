"""A contradicted reference label must be visible separately from other conflicts."""
import unittest
import receipt_compare as m
from test_receipt_compare import BASE,row
class ReferenceConflict(unittest.TestCase):
    def test_reference_run_conflict_and_other_matching_group(self):
        r=m.compare(BASE,[row(run_id=BASE["run_id"],receipt_group="9"*64,count=4),
                          row(run_id="3"*32,receipt_group="4"*64)],artifact_mode="exact")
        self.assertTrue(r["reference_run_label_conflicted"])
        self.assertFalse(r["reference_group_label_conflicted"])
        self.assertTrue(r["reference_conflict_requires_review"])
        self.assertEqual(r["matching_distinct_group_labels"],1)
        self.assertIsNone(r["independent_executions_verified"])
    def test_reference_group_conflict_separate_from_unrelated_label(self):
        r=m.compare(BASE,[row(run_id="4"*32,receipt_group=BASE["receipt_group"],count=4)],artifact_mode="exact")
        self.assertFalse(r["reference_run_label_conflicted"])
        self.assertTrue(r["reference_group_label_conflicted"])
        self.assertTrue(r["reference_conflict_requires_review"])
        unrelated=[row(run_id="3"*32,receipt_group="4"*64),row(run_id="3"*32,receipt_group="5"*64)]
        r=m.compare(BASE,unrelated,artifact_mode="exact")
        self.assertFalse(r["reference_conflict_requires_review"])
        self.assertEqual(r["conflicting_run_labels"],1)
    def test_same_reference_group_semantic_variant_not_conflict(self):
        r=m.compare(BASE,[row(run_id="4"*32,artifact_sha256="9"*64)],artifact_mode="semantic")
        self.assertFalse(r["reference_conflict_requires_review"])
        self.assertEqual(r["matching_distinct_group_labels"],0)
        self.assertFalse(r["execution_authorized"])
