import itertools,json,pathlib,random,subprocess,sys,unittest
if "SOURCE" not in globals(): SOURCE=pathlib.Path(__file__).with_name("assignment.py").read_text()
def cli(req):
    raw=req if isinstance(req,bytes) else json.dumps(req).encode()
    p=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
    return p.returncode,json.loads(p.stdout)
def oracle(matrix):
    n,m=len(matrix),len(matrix[0])
    if n>m:return None
    return min(((sum(matrix[i][j] for i,j in enumerate(p)),p) for p in itertools.permutations(range(m),n) if all(matrix[i][j] is not None for i,j in enumerate(p))),default=None)
class TestAssignment(unittest.TestCase):
    def verify(self,mat,ans):
        c,r=cli({"costs":mat});self.assertEqual(c,0)
        if ans is not None:
            self.assertEqual(r,{"status":"optimal","cost":ans[0],"columns":list(ans[1])})
        else:
            self.assertEqual(r["status"],"infeasible")
            w=r["witness"];rows=w["rows"];cols=w["neighbor_columns"]
            self.assertEqual(rows,sorted(set(rows)));self.assertTrue(rows)
            self.assertTrue(all(0<=i<len(mat) for i in rows))
            self.assertEqual(cols,sorted({j for i in rows for j,v in enumerate(mat[i]) if v is not None}))
            self.assertGreater(len(rows),len(cols));self.assertEqual(w["deficiency"],len(rows)-len(cols))
    def test_greedy_trap(self):
        self.verify([[1,2],[1,100]],(3,(1,0)))
    def test_negative_forbidden_rectangular(self):
        self.verify([[-3,None,5],[0,-5,-4]],(-8,(0,1)))
    def test_tie(self):
        self.verify([[0,0,0],[0,0,0]],(0,(0,1)))
    def test_hall_witness(self):
        for a in [[[1,None],[1,None]],[[1,2],[1,2],[1,2]],[[None]],[[1,2,None],[1,2,None],[1,2,None]]]:
            self.verify(a,None)
    def test_bruteforce_seeded(self):
        rnd=random.Random(20261231)
        for _ in range(96):
            n,m=rnd.randint(1,5),rnd.randint(1,6)
            a=[[None if rnd.random()<.30 else rnd.randint(-4,4) for _ in range(m)] for _ in range(n)]
            with self.subTest(a=a): self.verify(a,oracle(a))
    def test_bound(self):
        a=[[10**9]*16 for _ in range(16)]
        self.verify(a,(16*10**9,tuple(range(16))))
        self.verify([[-10**9]],(-10**9,(0,)))
    def test_invalid(self):
        for q in [{},{"costs":[]},{"costs":[[]]},{"costs":[[1],[1,2]]},{"costs":[[True]]},{"costs":[[0.5]]},{"costs":[[10**9+1]]},{"costs":[[0]*17]},{"costs":[[0]]*17},{"costs":[["x"]]},{"costs":[[0]],"extra":1},b'{"costs":[[0]],"costs":[[1]]}',b'{"costs":[[NaN]]}',b' '*262145]:
            with self.subTest(q=str(q)[:50]):self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
if __name__=="__main__":unittest.main()
