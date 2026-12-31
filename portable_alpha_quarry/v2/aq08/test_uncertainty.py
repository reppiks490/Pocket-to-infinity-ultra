import unittest,subprocess,sys,pathlib,json,random,itertools,decimal
SOURCE=sys.argv.pop(1) if len(sys.argv)>1 and sys.argv[1].startswith('"""') else pathlib.Path(__file__).with_name("uncertainty.py").read_text()
Z=[0]*7
def req(j,cov):
 return {"output_dimension":Z,"inputs":[{"name":"x"+str(i),"dimension":Z,"sensitivity":str(v),"sensitivity_dimension":Z} for i,v in enumerate(j)],"covariance":[[str(v) for v in row] for row in cov]}
def cli(obj,raw=False):
 p=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=obj if raw else json.dumps(obj).encode(),capture_output=True,timeout=5)
 assert not p.stderr,p.stderr
 return p.returncode,json.loads(p.stdout)
class Controls(unittest.TestCase):
 def test_independent(self):
  rc,r=cli(req([1,1],[[9,0],[0,16]]));self.assertEqual((rc,r["variance_exact"],r["standard_uncertainty_decimal_34sig"],r["covariance_rank"]),(0,"25/1","5",2))
 def test_correlated(self):
  rc,r=cli(req([1,2],[[4,3],[3,9]]));self.assertEqual(r["variance_exact"],"52/1");self.assertEqual(r["pair_contributions"],[{"inputs":["x0","x1"],"variance_exact":"12/1"}])
  rc,r=cli(req([1,2],[[4,-3],[-3,9]]));self.assertEqual(r["variance_exact"],"28/1");self.assertEqual(r["pair_contributions"][0]["variance_exact"],"-12/1")
 def test_singular_cancellation(self):
  for j,m,rank in [([1,-1],[[1,1],[1,1]],1),([0,0],[[2,1],[1,2]],2),([1,1],[[0,0],[0,0]],0)]:
   rc,r=cli(req(j,m));self.assertEqual((r["variance_exact"],r["standard_uncertainty_decimal_34sig"],r["covariance_rank"]),("0/1","0",rank))
 def test_psd_refusals(self):
  for m in ([[-1]],[[0,1],[1,1]],[[1,2],[2,1]],[[1,-1,-1],[-1,1,-1],[-1,-1,1]]):
   self.assertEqual(cli(req([0]*len(m),m)),(2,{"error":"covariance_not_psd"}))
  self.assertEqual(cli(req([1,1],[[1,0],[1,1]])),(2,{"error":"covariance_asymmetric"}))
 def test_units(self):
  x=req([2],[[3]]);x["output_dimension"]=[1,0,0,0,0,0,0];x["inputs"][0]["dimension"]=Z;x["inputs"][0]["sensitivity_dimension"]=x["output_dimension"]
  rc,r=cli(x);self.assertEqual(r["variance_dimension"],[2,0,0,0,0,0,0]);self.assertEqual(r["variance_exact"],"12/1")
  x["inputs"][0]["sensitivity_dimension"]=Z;self.assertEqual(cli(x),(2,{"error":"dimension_mismatch"}))
 def test_decimal_precision(self):
  rc,r=cli(req(["0.1"],[["0.01"]]));self.assertEqual(r["variance_exact"],"1/10000");self.assertEqual(decimal.Decimal(r["standard_uncertainty_decimal_34sig"]),decimal.Decimal("0.01"))
  rc,r=cli(req([1],[[2]]));self.assertTrue(r["standard_uncertainty_decimal_34sig"].startswith("1.414213562373095048801688724209698"))
 def test_gram_oracle(self):
  rng=random.Random(8229)
  for n in range(1,7):
   for _ in range(5):
    A=[[rng.randint(-3,3) for _ in range(n)] for _ in range(n)];c=[[sum(a*b for a,b in zip(x,y)) for y in A] for x in A];j=[rng.randint(-3,3) for _ in A]
    expected=sum(sum(j[i]*A[i][k] for i in range(n))**2 for k in range(n))
    rc,r=cli(req(j,c));self.assertEqual((rc,r["variance_exact"]),(0,str(expected)+"/1"))
 def test_bounds(self):
  n=16; r=cli(req([1]*n,[[int(i==k) for k in range(n)] for i in range(n)]));self.assertEqual(r[1]["variance_exact"],"16/1")
  self.assertEqual(cli(req([1]*17,[[0]*17]*17)),(2,{"error":"input_count"}))
  self.assertEqual(cli(b' '*65537,True),(2,{"error":"input_limit"}));self.assertEqual(cli(req([1],[])),(2,{"error":"covariance_shape"}))
 def test_invalid(self):
  for val in ["NaN","1e4",True,"1.0000000000001",0]:
   x=req([1],[[1]]);x["inputs"][0]["sensitivity"]=val;self.assertEqual(cli(x),(2,{"error":"invalid_decimal"}))
  self.assertEqual(cli(b'{"inputs":[],"inputs":[]}',True),(2,{"error":"duplicate_json_key"}))
if __name__=="__main__":unittest.main()
