import json,sys,itertools,random,subprocess,pathlib,unittest
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("capacitated.py").read_text()
def cli(req=None,raw=None):
    r=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=raw if raw is not None else json.dumps(req).encode(),capture_output=True,timeout=8)
    return r.returncode,json.loads(r.stdout)
def brute(a,c):
    n,m=len(a),len(c);best=None
    for p in itertools.product(range(m),repeat=n):
        if any(a[i][j] is None for i,j in enumerate(p)) or any(p.count(j)>c[j] for j in range(m)):continue
        q=(sum(a[i][j] for i,j in enumerate(p)),list(p))
        if best is None or q<best:best=q
    return best
class Test(unittest.TestCase):
    def oracle(self,a,c):
        rc,o=cli({"costs":a,"capacities":c});self.assertEqual(rc,0);best=brute(a,c)
        if best is None:
            self.assertEqual(o["status"],"infeasible");w=o["witness"];rows=w["rows"]
            self.assertTrue(rows and len(rows)==len(set(rows)))
            neighbors=sorted({j for i in rows for j,v in enumerate(a[i]) if v is not None})
            self.assertEqual(w["neighbor_columns"],neighbors);self.assertEqual(w["neighbor_capacity"],sum(c[j] for j in neighbors));self.assertEqual(w["deficiency"],len(rows)-sum(c[j] for j in neighbors));self.assertGreater(w["deficiency"],0)
        else:
            self.assertEqual(o["status"],"optimal");self.assertEqual((o["cost"],o["columns"]),best)
            self.assertEqual(o["used_capacities"],[best[1].count(j) for j in range(len(c))]);self.assertEqual(o["remaining_capacities"],[x-y for x,y in zip(c,o["used_capacities"])])
    def test_fixed(self):
        for a,c in [([[1,2],[1,2],[1,2]],[2,1]),([[0,0],[0,0],[0,0]],[2,2]),([[-4,None],[-9,3],[-3,-2]],[2,1]),([[1],[2]],[1]),([[0,1],[0,1]],[0,2]),([[None,3],[None,4]],[5,1]),([[None]],[0]),([[0],[0],[0]],[3])]:
            self.oracle(a,c)
    def test_seeded(self):
        r=random.Random(60603)
        for _ in range(96):
            n,m=r.randrange(1,7),r.randrange(1,5)
            self.oracle([[None if r.randrange(5)==0 else r.randrange(-9,10) for j in range(m)] for i in range(n)],[r.randrange(4) for j in range(m)])
    def test_full_bound(self):
        a=[[0]*8 for i in range(12)];c=[2]*8;rc,o=cli({"costs":a,"capacities":c})
        self.assertEqual(rc,0);self.assertEqual(o["columns"],[0,0,1,1,2,2,3,3,4,4,5,5]);self.assertEqual(o["remaining_capacities"],[0]*6+[2,2])
        rc,o=cli({"costs":[[-10**9]]*12,"capacities":[12]});self.assertEqual(rc,0);self.assertEqual(o["cost"],-12*10**9)
        rc,o=cli({"costs":[[0]]*12,"capacities":[0]});self.assertEqual(rc,0);self.assertEqual(o["witness"]["deficiency"],1)
    def test_one_to_one(self):
        # All unit capacities reduce to distinct-column assignment; independent oracle above.
        self.oracle([[3,1,2],[0,4,3],[1,0,6]],[1,1,1])
    def test_refusal(self):
        v={"costs":[[0]],"capacities":[1]}
        for x in [{},[],{**v,"extra":1},{**v,"costs":[]},{**v,"costs":[[0]]*13},{**v,"costs":[[]]},{**v,"costs":[[0]*9],"capacities":[1]*9},{**v,"costs":[[0],[1,2]]},{**v,"costs":[[True]]},{**v,"costs":[[1.0]]},{**v,"costs":[[10**9+1]]},{**v,"capacities":[]},{**v,"capacities":[True]},{**v,"capacities":[-1]},{**v,"capacities":[13]},{"costs":[[0,0]],"capacities":[12,5]}]:
            self.assertEqual(cli(x),(2,{"error":"invalid_request"}))
        for raw in [b'{"costs":[[0]],"capacities":[1],"capacities":[2]}',b'{"costs":[[NaN]],"capacities":[1]}',b'\xff',b' '*262145]:
            self.assertEqual(cli(raw=raw),(2,{"error":"invalid_request"}))
    def test_determinism(self):
        a={"costs":[[0,0],[0,0],[0,0]],"capacities":[2,2]};self.assertEqual(cli(a),cli(a))
if __name__=="__main__":unittest.main()
