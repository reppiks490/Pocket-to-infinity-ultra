import hashlib,json,subprocess,sys,unittest,copy
from portable_lattice.l07.impact.impact_audit import audit,MAX_ROWS,MAX_INPUT_BYTES

def spec(before,after,children):return dict(parents_before=before,parents_after=after,children=children,parent_keys=["id"],child_keys=["fk"])
def fixture():return spec([{"id":1},{"id":2},{"id":2},{"id":3}],[{"id":2},{"id":3},{"id":3},{"id":4}],[{"fk":1},{"fk":2},{"fk":3},{"fk":4},{},{"fk":None}])
class ImpactTests(unittest.TestCase):
    def test_transitions_and_indices(self):
        x=fixture();y=copy.deepcopy(x);r=audit(x);self.assertEqual(x,y)
        self.assertEqual(r["changed_indices"],[0,1,2,3])
        for a,b,i in [("valid","orphan",0),("ambiguous","valid",1),("valid","ambiguous",2),("orphan","valid",3),("absent","absent",4),("null","null",5)]:
            self.assertEqual(r["matrix"][a][b],1);self.assertEqual(r["indices"][a][b],[i])
        self.assertEqual(r["counts"],{"children":6,"changed":4,"unchanged":2})
    def test_typed_witness(self):
        r=audit(spec([{"id":True},{"id":1},{"id":0.0},{"id":-0.0}],[{"id":1},{"id":-0.0},{"id":-0.0}],[{"fk":True},{"fk":1},{"fk":0.0},{"fk":-0.0}]))
        self.assertEqual(r["indices"]["valid"]["orphan"],[0,2]);self.assertEqual(r["indices"]["valid"]["valid"],[1]);self.assertEqual(r["indices"]["valid"]["ambiguous"],[3])
    def test_parent_reordering(self):
        r=audit(spec([{"id":1},{"id":2}],[{"id":2},{"id":1}],[{"fk":1},{"fk":2}]))
        self.assertEqual(r["changed_indices"],[]);self.assertEqual(r["matrix"]["valid"]["valid"],2)
        self.assertNotEqual(r["before"]["receipt"]["children"],r["after"]["receipt"]["children"])
    def test_conservation(self):
        r=audit(fixture());m=r["matrix"]
        for k in m:
            self.assertEqual(sum(m[k].values()),r["before"]["receipt"]["counts"]["children"][k])
            self.assertEqual(sum(m[i][k] for i in m),r["after"]["receipt"]["counts"]["children"][k])
        self.assertEqual(sorted(i for a in r["indices"].values() for b in a.values() for i in b),list(range(6)))
    def test_composite_absent_precedence(self):
        x={"parents_before":[{"a":1,"b":2}],"parents_after":[{"a":1,"b":2}],"children":[{"x":None},{"x":None,"y":2},{"x":1,"y":2}],"parent_keys":["a","b"],"child_keys":["x","y"]}
        r=audit(x);self.assertEqual(r["indices"]["absent"]["absent"],[0]);self.assertEqual(r["indices"]["null"]["null"],[1]);self.assertEqual(r["indices"]["valid"]["valid"],[2])
    def test_empty(self):
        r=audit(spec([],[],[]));self.assertEqual(r["counts"],dict(children=0,changed=0,unchanged=0))
    def test_invalid_schema_and_values(self):
        for x in [spec([{"id":2**53}],[],[]),spec([],[],[{"fk":[]}]),spec([{"id":float("nan")}],[],[]),spec([],[],[{"fk":"\ud800"}])]:
            with self.assertRaises(ValueError):audit(x)
        x=spec([],[],[]);x["children_after"]=[]
        with self.assertRaises(ValueError):audit(x)
        x=spec([],[],[]);x["parent_keys"]=["id","id"]
        with self.assertRaises(ValueError):audit(x)
    def test_bounds(self):
        with self.assertRaises(ValueError):audit(spec([{"id":1}]*(MAX_ROWS+1),[],[]))
        with self.assertRaises(ValueError):audit(spec([{"id":"a"*4096}]*1500,[],[]))
    def test_receipt_hashes(self):
        x=fixture();r=audit(x)
        def sha(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")).hexdigest()
        self.assertEqual(r["input_sha256"]["children"],sha(x["children"]))
        self.assertEqual(r["input_sha256"]["parents_before"],sha(x["parents_before"]))
        for side in ["before","after"]:self.assertEqual(r[side]["sha256"],sha(r[side]["receipt"]))
    def test_cli(self):
        argv=[sys.executable,"-m","portable_lattice.l07.impact.impact_audit"]
        raw=json.dumps(fixture()).encode();a=subprocess.run(argv,input=raw,capture_output=True,check=True);b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout);self.assertEqual(json.loads(a.stdout),audit(json.loads(raw)))
        for bad in [b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=bad,capture_output=True);self.assertEqual(r.returncode,2);self.assertIn("error",json.loads(r.stdout))
if __name__=="__main__":unittest.main()

