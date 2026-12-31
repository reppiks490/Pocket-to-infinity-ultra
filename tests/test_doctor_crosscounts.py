"""Synthetic contradictory same-snapshot aggregate receipts."""
import contextlib,io,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class DoctorCrossCounts(unittest.TestCase):
    def render(self,x,args=("--summary",)):
        with patch.object(sys,"argv",["pocket.py","doctor",*args]),patch.object(pocket,"inventory",return_value=x),contextlib.redirect_stdout(io.StringIO()) as o:
            self.assertEqual(pocket.main(),0)
        return o.getvalue()
    def evidence(self):
        return {"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"catalog_status":"ready","bridge_present":False,
                "total":4,"executable":2,"references":2,"registry":{"record_identity_status":"checked",
                "record_valid_id_rows":4,"record_distinct_valid_ids":4,"record_invalid_id_rows":0,
                "record_duplicate_surplus_rows":0,"record_invalid_identity_rows":0,"rows":4,
                "identity_status":"checked","identity_matched_rows":4,"identity_unmatched_or_ambiguous_rows":0,
                "distinct_valid_smoke_paths":3,"metadata_invalid_rows":0}}
    def test_cross_snapshot_impossible_match_counts(self):
        mutations=(
            {"record_distinct_valid_ids":2,"record_duplicate_surplus_rows":2},
            {"record_valid_id_rows":2,"record_distinct_valid_ids":2,"record_invalid_id_rows":2},
            {"record_invalid_identity_rows":1},
            {"record_identity_status":"unavailable"},
            {"record_duplicate_surplus_rows":2},
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                x=self.evidence();x["registry"].update(mutation)
                out=self.render(x)
                self.assertIn("Registry identity: unknown",out)
                self.assertIn("Matched smoke paths: unknown",out)
                self.assertNotIn("4 matched",out)
    def test_legacy_total_is_an_independent_upper_bound(self):
        x=self.evidence()
        for k in tuple(x["registry"]):
            if k.startswith("record_"):del x["registry"][k]
        x.update(total=3,executable=2,references=1)
        self.assertIn("Registry identity: unknown",self.render(x))
        x.update(total=4,executable=2,references=2)
        self.assertIn("Registry identity: 4 matched",self.render(x))
    def test_consistent_evidence_and_raw_json(self):
        x=self.evidence()
        self.assertIn("Registry identity: 4 matched",self.render(x))
        self.assertIn("Matched smoke paths: 3",self.render(x))
        x["registry"]["record_invalid_identity_rows"]=1
        self.assertEqual(json.loads(self.render(x,args=())),x)
if __name__=="__main__":unittest.main()
