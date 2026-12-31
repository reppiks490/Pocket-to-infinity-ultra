import sys, json, unittest, itertools, random, subprocess, pathlib
if "SOURCE" not in globals():
    SOURCE=pathlib.Path(__file__).with_name("sensitivity.py").read_text()
    PIN=pathlib.Path(__file__).with_name("assignment.py").read_text()
def cli(req=None, raw=None, pin=PIN):
    pre="PIN="+repr(pin)+"\n"
    r=subprocess.run([sys.executable,"-I","-B","-c",pre+SOURCE],input=raw if raw is not None else json.dumps(req).encode(),capture_output=True,timeout=5)
    return r.returncode,json.loads(r.stdout)
def brute(a,excluded=None):
    return sorted((sum(a[i][j] for i,j in enumerate(p)),list(p)) for p in itertools.permutations(range(len(a[0])),len(a)) if all(a[i][j] is not None and (i,j)!=excluded for i,j in enumerate(p)))
class Test(unittest.TestCase):
    def witness(self,a,w):
        rows=w["rows"]; cols=sorted({j for i in rows for j,c in enumerate(a[i]) if c is not None})
        self.assertEqual(cols,w["neighbor_columns"]);self.assertGreater(w["deficiency"],0);self.assertEqual(len(rows)-len(cols),w["deficiency"])
    def oracle(self,a):
        rc,o=cli({"costs":a}); self.assertEqual(rc,0)
        b=brute(a)
        if not b:
            self.assertEqual(o["status"],"infeasible");self.witness(a,o["witness"]);return
        self.assertEqual((o["optimal"]["cost"],o["optimal"]["columns"]),b[0])
        self.assertEqual(o["unique_optimum"],len(b)==1 or b[1][0]>b[0][0])
        self.assertEqual(o["second_best_different"],None if len(b)==1 else {"cost":b[1][0],"columns":b[1][1],"delta":b[1][0]-b[0][0]})
        self.assertEqual(o["solver_calls"],len(a)+1)
        self.assertEqual(len(o["exclusions"]),len(a))
        k=0
        for i,j in enumerate(b[0][1]):
            e=o["exclusions"][i];self.assertEqual(e["excluded"],[i,j]); q=brute(a,(i,j))
            if not q:
                aa=[r[:] for r in a];aa[i][j]=None
                self.assertEqual(e["status"],"infeasible");self.witness(aa,e["witness"]);continue
            self.assertEqual((e["cost"],e["columns"]),q[0]);self.assertEqual(e["delta"],q[0][0]-b[0][0]);k+=e["delta"]==0
        self.assertEqual(o["zero_delta_exclusions"],k)
    def test_fixed(self):
        for a in [[[1,4],[2,3]],[[0,0],[0,0]],[[-9,-8,1],[-7,None,-2]],[[None]],[[1],[2]],[[0,None],[None,0]],[[1,2]],[[0,0,0],[0,0,0]]]:
            self.oracle(a)
    def test_random(self):
        r=random.Random(606)
        for _ in range(60):
            n,m=r.randrange(1,6),r.randrange(1,7)
            self.oracle([[None if r.randrange(4)==0 else r.randrange(-9,10) for j in range(m)] for i in range(n)])
    def test_bounds(self):
        a=[[0 if i==j else 1 for j in range(10)] for i in range(10)]
        rc,o=cli({"costs":a});self.assertEqual(rc,0);self.assertTrue(o["unique_optimum"]);self.assertEqual(o["second_best_different"]["delta"],2);self.assertEqual(o["solver_calls"],11)
        rc,o=cli({"costs":[[-10**9,10**9]]});self.assertEqual(rc,0);self.assertEqual(o["second_best_different"]["delta"],2*10**9)
    def test_refusal(self):
        for req in [[],{},{"costs":[]},{"costs":[[]]},{"costs":[[0],[1,2]]},{"costs":[[True]]},{"costs":[[1.0]]},{"costs":[[10**9+1]]},{"costs":[[0]*11]},{"costs":[[0]]*11},{"costs":[[0]],"x":1}]:
            self.assertEqual(cli(req),(2,{"error":"invalid_request"}))
        for raw in [b'{"costs":[[0]],"costs":[[1]]}',b'{"costs":[[NaN]]}',b'\xff',b' '*262145]:
            self.assertEqual(cli(raw=raw),(2,{"error":"invalid_request"}))
    def test_pin(self):
        self.assertEqual(cli({"costs":[[0]]},pin=PIN+"\n# tamper"),(2,{"error":"dependency_integrity"}))
    def test_deterministic(self):
        a={"costs":[[0,0,0],[0,0,0]]}
        self.assertEqual(cli(a),cli(a))
if __name__=="__main__":unittest.main()
