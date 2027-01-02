import json,copy,hashlib,subprocess,sys,unittest
from portable_lattice.l02.e04.pipeline import reconcile,MAX_INPUT_BYTES
from unittest.mock import patch

def fixture():
    return {"crosswalk":{"source_vocab":[True,1,"1"],"target_vocab":["bool","int","text"],"selected_version":"v2","cardinality":"one_to_one","edges":[{"source":True,"target":"bool","version":"v2"},{"source":1,"target":"int","version":"v2"},{"source":"1","target":"text","version":"v2"}]},"before":[{"id":1,"cat":True},{"id":2,"cat":1},{"id":2,"cat":1},{"id":3,"cat":"1"}],"after":[{"id":1,"cat":"bool"},{"id":2,"cat":"int"},{"id":3,"cat":"text"}],"category_field":"cat","key_fields":["id"]}
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
class E04Tests(unittest.TestCase):
    def test_fixed_typed_projection_and_duplicate_residual(self):
        req=fixture();original=copy.deepcopy(req);r=reconcile(req)
        self.assertEqual(req,original)
        self.assertEqual(r["delta"]["unchanged_rows"],3);self.assertEqual(r["delta"]["removed_rows"],1)
        self.assertEqual(r["delta"]["duplicate_key_groups"],1)
        self.assertEqual(r["counts"]["before_source"],[{"category":"1","count":1},{"category":1,"count":2},{"category":True,"count":1}])
        self.assertEqual(r["counts"]["projected_before_target"],[{"category":"bool","count":1},{"category":"int","count":2},{"category":"text","count":1}])
    def test_receipt_hashes(self):
        req=fixture();r=reconcile(req)
        self.assertEqual(r["input_sha256"]["before"],sha(req["before"]))
        self.assertEqual(r["input_sha256"]["after"],sha(req["after"]))
        self.assertEqual(r["input_sha256"]["crosswalk"],sha(req["crosswalk"]))
        for stage in r["stages"]:self.assertEqual(stage["sha256"],sha(stage["receipt"]))
        self.assertEqual(r["stages"][-1]["receipt"],r["delta"])
    def test_missing_or_null_category_refused(self):
        for sides in ["before","after"]:
            for missing in [True,False]:
                req=fixture()
                if missing:del req[sides][0]["cat"]
                else:req[sides][0]["cat"]=None
                with self.assertRaises(ValueError):reconcile(req)
    def test_unknown_category_no_delta(self):
        req=fixture();req["before"][0]["cat"]="unknown"
        with patch("portable_lattice.l02.e04.pipeline.multiset_delta.compare") as d:
            with self.assertRaises(ValueError):reconcile(req)
            d.assert_not_called()
        req=fixture();req["after"][0]["cat"]="unknown"
        with patch("portable_lattice.l02.e04.pipeline.multiset_delta.compare") as d:
            with self.assertRaises(ValueError):reconcile(req)
            d.assert_not_called()
    def test_crosswalk_invalid_no_downstream(self):
        req=fixture();req["crosswalk"]["edges"].pop()
        with patch("portable_lattice.l02.e04.pipeline.foreign_key_audit.audit") as f:
            with self.assertRaises(ValueError):reconcile(req)
            f.assert_not_called()
    def test_signed_zero_and_unsafe_integer_refusal(self):
        for v in [-0.0,2**53,float("inf"),None]:
            req=fixture();req["crosswalk"]["source_vocab"][0]=v
            with self.assertRaises(ValueError):reconcile(req)
        req=fixture();req["before"][0]["cat"]=-0.0
        with self.assertRaises(ValueError):reconcile(req)
        req=fixture();req["before"][0]["payload"]=-0.0
        with self.assertRaises(ValueError):reconcile(req)
    def test_category_key_refusal(self):
        req=fixture();req["key_fields"]=["cat"]
        with self.assertRaises(ValueError):reconcile(req)
    def test_many_to_one_and_unobserved(self):
        req=fixture();req["crosswalk"]["cardinality"]="many_to_one"
        req["crosswalk"]["target_vocab"]=["bool","text"]
        req["crosswalk"]["edges"][1]["target"]="bool"
        req["after"][1]["cat"]="bool"
        req["before"].pop()
        r=reconcile(req);self.assertEqual(r["counts"]["before_source"][0]["count"],0)
    def test_cli(self):
        argv=[sys.executable,"-m","portable_lattice.l02.e04.pipeline"]
        raw=canon(fixture());a=subprocess.run(argv,input=raw,capture_output=True,check=True);b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout);self.assertEqual(json.loads(a.stdout),reconcile(json.loads(raw)))
        for bad in [b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=bad,capture_output=True);self.assertEqual(r.returncode,2);self.assertIn("error",json.loads(r.stdout))
if __name__=="__main__":unittest.main()

