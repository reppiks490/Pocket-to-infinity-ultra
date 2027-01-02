"""Missing artifact claims remain visible separately from accepted alternatives."""
import itertools,unittest
import receipt_compare as c
from test_receipt_compare import BASE,row
class MissingGroups(unittest.TestCase):
    def test_missing_mixed_and_only_groups_are_separate(self):
        a=row(run_id="3"*32,receipt_group="4"*64)
        absent=dict(a,run_id="5"*32,artifact_sha256=None)
        only=row(run_id="6"*32,receipt_group="7"*64,artifact_sha256=None)
        reference=dict(BASE,run_id="8"*32,artifact_sha256=None)
        for order in itertools.permutations([a,absent,only,reference]):
            r=c.compare(BASE,order,artifact_mode="semantic")
            self.assertEqual(r["matching_distinct_group_labels"],1)
            self.assertEqual(r["matching_group_artifact_evidence"]["exact_only"],1)
            self.assertEqual(r["missing_artifact_evidence"],{"matching_groups_with_missing_labels":1,"unmatched_groups_with_missing_labels":1,"reference_group_has_missing_label":True})
    def test_invalid_or_conflicting_labels_not_counted_as_missing(self):
        a=row(run_id="3"*32,receipt_group="4"*64,artifact_sha256=None)
        conflict=dict(a,artifact_sha256="9"*64)
        wrong=dict(a,run_id="5"*32,receipt_group="6"*64,generation=999)
        r=c.compare(BASE,[a,conflict,wrong],artifact_mode="semantic")
        self.assertEqual(r["missing_artifact_evidence"],{"matching_groups_with_missing_labels":0,"unmatched_groups_with_missing_labels":0,"reference_group_has_missing_label":False})
    def test_none_scope_not_missing(self):
        a=row(run_id="3"*32,receipt_group="4"*64,artifact_sha256=None)
        r=c.compare(dict(BASE,artifact_sha256=None),[a],artifact_mode="none")
        self.assertEqual(r["missing_artifact_evidence"],{"matching_groups_with_missing_labels":0,"unmatched_groups_with_missing_labels":0,"reference_group_has_missing_label":False})
