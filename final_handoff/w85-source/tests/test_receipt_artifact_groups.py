"""Group-level artifact evidence must not depend on row arrival order."""
import itertools,unittest
import receipt_compare as c
from test_receipt_compare import BASE,row

class ArtifactGroups(unittest.TestCase):
    def test_mixed_exact_and_variable_group_is_order_invariant(self):
        a=row(run_id="3"*32,receipt_group="4"*64)
        b=dict(a,run_id="5"*32,artifact_sha256="9"*64)
        d=row(run_id="6"*32,receipt_group="7"*64,artifact_sha256="8"*64)
        e=row(run_id="8"*32,receipt_group="9"*64)
        for order in itertools.permutations([a,b,d,e]):
            r=c.compare(BASE,order,artifact_mode="semantic")
            self.assertEqual(r["matching_distinct_group_labels"],3)
            self.assertEqual(r["matching_group_artifact_evidence"],
                {"exact_only":1,"variant_only":1,"exact_and_variant":1,"not_applicable":0})
    def test_invalid_or_conflicting_rows_do_not_certify_variants(self):
        a=row(run_id="3"*32,receipt_group="4"*64)
        invalid=dict(a,run_id="5"*32,artifact_sha256=None)
        conflict=row(run_id="6"*32,receipt_group="7"*64,artifact_sha256="8"*64)
        other=dict(conflict,result_sha256="9"*64)
        r=c.compare(BASE,[a,invalid,conflict,other],artifact_mode="semantic")
        self.assertEqual(r["matching_group_artifact_evidence"],
            {"exact_only":1,"variant_only":0,"exact_and_variant":0,"not_applicable":0})
    def test_exact_and_absent_scope_stay_distinct(self):
        a=row(run_id="3"*32,receipt_group="4"*64)
        self.assertEqual(c.compare(BASE,[a],artifact_mode="exact")["matching_group_artifact_evidence"],
            {"exact_only":1,"variant_only":0,"exact_and_variant":0,"not_applicable":0})
        base=row(artifact_sha256=None);a=dict(a,artifact_sha256=None)
        self.assertEqual(c.compare(base,[a],artifact_mode="none")["matching_group_artifact_evidence"],
            {"exact_only":0,"variant_only":0,"exact_and_variant":0,"not_applicable":1})
if __name__=="__main__":unittest.main()
