"""A matching group can contain a contradictory run even if another run matches."""
import itertools,unittest
import receipt_compare as c
from test_receipt_compare import BASE,row
class Contamination(unittest.TestCase):
    def test_conflicting_run_touches_otherwise_matching_groups(self):
        a=row(run_id='3'*32,receipt_group='4'*64)
        b=dict(a,receipt_group='5'*64)
        other1=row(run_id='6'*32,receipt_group='4'*64)
        other2=row(run_id='7'*32,receipt_group='5'*64)
        clean=row(run_id='8'*32,receipt_group='9'*64)
        for rows in itertools.permutations([a,b,other1,other2,clean]):
            r=c.compare(BASE,rows,artifact_mode='exact')
            self.assertEqual(r['matching_distinct_group_labels'],3)
            self.assertEqual(r['matching_groups_with_conflicting_run_labels'],2)
            self.assertEqual(r['matching_groups_without_observed_label_conflict'],1)
            self.assertIsNone(r['independent_executions_verified'])
    def test_reference_conflict_withholds_strict_count(self):
        a=row(run_id=BASE['run_id'],receipt_group='4'*64)
        b=row(run_id='5'*32,receipt_group='6'*64)
        r=c.compare(BASE,[a,b],artifact_mode='exact')
        self.assertEqual(r['matching_distinct_group_labels'],1)
        self.assertIsNone(r['matching_groups_without_observed_label_conflict'])
    def test_semantic_variance_without_conflict_preserved(self):
        a=row(run_id='3'*32,receipt_group='4'*64)
        b=dict(a,run_id='5'*32,artifact_sha256='6'*64)
        r=c.compare(BASE,[a,b],artifact_mode='semantic')
        self.assertEqual(r['matching_groups_with_conflicting_run_labels'],0)
        self.assertEqual(r['matching_groups_without_observed_label_conflict'],1)
    def test_reference_group_touched_by_other_conflicted_run(self):
        a=row(run_id='3'*32,receipt_group=BASE['receipt_group'])
        b=dict(a,receipt_group='4'*64)
        r=c.compare(BASE,[a,b],artifact_mode='exact')
        self.assertFalse(r['reference_group_label_conflicted'])
        self.assertTrue(r['reference_group_touched_by_conflicting_run_label'])
        self.assertTrue(r['reference_conflict_requires_review'])
        self.assertIsNone(r['matching_groups_without_observed_label_conflict'])
