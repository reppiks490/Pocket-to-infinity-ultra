import json,subprocess,sys,unittest
from pathlib import Path
root=Path(__file__).parent
def run(a):
    return subprocess.run([sys.executable,"-B",str(root/"pair_quality.py")],input=json.dumps(a,ensure_ascii=True).encode(),capture_output=True,timeout=10)
def pair(i,l,r):return {"id":f"P{i}","left":l,"right":r}
class Tests(unittest.TestCase):
    def test_example(self):
        a={"pairs":[pair(1,{"x":None,"zero":0},{"x":"","zero":False}),pair(2,{"x":0},{"y":"text"}),pair(3,{},{"x":None}),pair(4,{}, {})]}
        p=run(a);self.assertEqual(p.returncode,0,p.stderr);d=json.loads(p.stdout)
        self.assertIn("fields",d);f={x["field"]:x for x in d["fields"]};x=f["x"]
        self.assertEqual(x["statuses"],{"agreed":0,"conflict":1,"left_only":1,"right_only":1,"both_absent":1})
        self.assertEqual(x["left"],{"absent":2,"null":1,"blank":0,"zero":1,"boolean":0,"integer":0,"text":0})
        self.assertEqual(x["right"],{"absent":2,"null":1,"blank":1,"zero":0,"boolean":0,"integer":0,"text":0})
        self.assertEqual(x["both_present"],1);self.assertEqual(x["agreement_fraction"],"0")
        self.assertEqual(f["zero"]["statuses"]["conflict"],1)
        self.assertIsNone(f["y"]["agreement_fraction"])
        for pair0,out in zip(a["pairs"],d["pair_receipts"]):
            rec=out["receipt"];left={f["field"]:f["left"]["value"] for f in rec["fields"] if f["left"]["present"]};right={f["field"]:f["right"]["value"] for f in rec["fields"] if f["right"]["present"]}
            self.assertEqual(json.dumps(left,sort_keys=True),json.dumps(pair0["left"],sort_keys=True));self.assertEqual(json.dumps(right,sort_keys=True),json.dumps(pair0["right"],sort_keys=True))
    def test_max(self):
        pairs=[pair(i,{f"l{j}":None for j in range(128)},{f"r{j}":0 for j in range(128)}) for i in range(64)]
        p=run({"pairs":pairs});self.assertEqual(p.returncode,0,p.stderr);d=json.loads(p.stdout);self.assertEqual(len(d["fields"]),256)
        for f in d["fields"]:
            self.assertEqual(sum(f["statuses"].values()),64);self.assertEqual(f["both_present"],0);self.assertIsNone(f["agreement_fraction"])
        self.assertEqual(p.stdout,run({"pairs":pairs}).stdout)
    def test_refusals(self):
        for a in [{"pairs":[]},{"pairs":[pair(0,{},{}),pair(0,{}, {})]},{"pairs":[pair(0,{"x":1.0},{})]},{"pairs":[pair(i,{}, {}) for i in range(65)]},{"pairs":[pair(0,{f"a{j}":0 for j in range(128)},{f"b{j}":0 for j in range(128)}),pair(1,{"extra":0},{})]}]:
            p=run(a);self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
