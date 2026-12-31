import json,sys,subprocess,pathlib,unittest,random
if len(sys.argv)>2 and sys.argv[1].startswith('"""'):
 SOURCE=sys.argv.pop(1);ORACLE=sys.argv.pop(1)
else:
 root=pathlib.Path(__file__).parent;SOURCE=(root/"multi.py").read_text();ORACLE=(root/"oracle-uncertainty.py").read_text()
Z=[0]*7
def req(j,c):
 n=len(c)
 return {"inputs":[{"name":"x"+str(i),"dimension":Z} for i in range(n)],"outputs":[{"name":"y"+str(i),"dimension":Z,"sensitivities":[{"value":str(v),"dimension":Z} for v in row]} for i,row in enumerate(j)],"covariance":[[str(v) for v in row] for row in c]}
def run(src,x,raw=False):
 p=subprocess.run([sys.executable,"-I","-B","-c",src],input=x if raw else json.dumps(x).encode(),capture_output=True,timeout=5)
 assert not p.stderr,p.stderr
 return p.returncode,json.loads(p.stdout)
def cli(x,raw=False):return run(SOURCE,x,raw)
def scalar(x,i):
 y=x["outputs"][i]
 return run(ORACLE,{"output_dimension":y["dimension"],"inputs":[dict(a,sensitivity=b["value"],sensitivity_dimension=b["dimension"]) for a,b in zip(x["inputs"],y["sensitivities"])],"covariance":x["covariance"]})
class Controls(unittest.TestCase):
 def test_signed_cross(self):
  rc,r=cli(req([[1,1],[1,-1]],[[4,-1],[-1,9]]))
  self.assertEqual(r["covariance_exact"],[["11/1","-5/1"],["-5/1","15/1"]]);self.assertEqual(r["output_covariance_rank"],2)
 def test_dimension(self):
  x=req([[1,0],[0,1]],[[4,2],[2,9]])
  L=[1,0,0,0,0,0,0];T=[0,0,1,0,0,0,0]
  x["inputs"][0]["dimension"]=L;x["inputs"][1]["dimension"]=T
  for y,d in zip(x["outputs"],[L,T]):
   y["dimension"]=d
   for a,inp in zip(y["sensitivities"],x["inputs"]):a["dimension"]=[k-j for k,j in zip(d,inp["dimension"])]
  rc,r=cli(x);self.assertEqual(r["covariance_dimensions"][0][1],[1,0,1,0,0,0,0]);self.assertEqual(r["covariance_exact"][0][1],"2/1")
  x["outputs"][0]["sensitivities"][1]["dimension"]=Z;self.assertEqual(cli(x),(2,{"error":"dimension_mismatch"}))
 def test_singular(self):
  rc,r=cli(req([[1,-1],[1,1],[0,0]],[[1,1],[1,1]]))
  self.assertEqual(r["covariance_exact"],[["0/1","0/1","0/1"],["0/1","4/1","0/1"],["0/1","0/1","0/1"]]);self.assertEqual((r["input_covariance_rank"],r["output_covariance_rank"]),(1,1))
  rc,r=cli(req([[1,2],[2,-1]],[[0,0],[0,0]]));self.assertEqual(r["output_covariance_rank"],0)
 def test_gram_and_scalar_oracle(self):
  rng=random.Random(8082)
  for case in range(20):
   n=1+case%5;m=1+case%4;p=1+(case+2)%3
   A=[[rng.randint(-3,3) for k in range(p)] for i in range(n)]
   J=[[rng.randint(-3,3) for i in range(n)] for j in range(m)]
   C=[[sum(a*b for a,b in zip(x,y)) for y in A] for x in A]
   JA=[[sum(J[i][k]*A[k][l] for k in range(n)) for l in range(p)] for i in range(m)]
   expected=[[str(sum(a*b for a,b in zip(x,y)))+"/1" for y in JA] for x in JA]
   x=req(J,C);rc,r=cli(x);self.assertEqual((rc,r["covariance_exact"]),(0,expected))
   for i in range(m):
    rc,s=scalar(x,i);self.assertEqual((rc,s["variance_exact"],s["standard_uncertainty_decimal_34sig"]),(0,expected[i][i],r["standard_uncertainties_decimal_34sig"][i]))
 def test_decimal(self):
  x=req([["0.1"],["-0.2"]],[["0.01"]]);rc,r=cli(x);self.assertEqual(r["covariance_exact"],[["1/10000","-1/5000"],["-1/5000","1/2500"]])
 def test_indefinite(self):
  for C in ([[1,2],[2,1]],[[0,1],[1,0]],[[1,-1,-1],[-1,1,-1],[-1,-1,1]]):
   self.assertEqual(cli(req([[0]*len(C)],C)),(2,{"error":"covariance_not_psd"}))
  self.assertEqual(cli(req([[1,1]],[[1,0],[1,1]])),(2,{"error":"covariance_asymmetric"}))
 def test_bounds(self):
  n=16;m=8;x=req([[int(i==j) for i in range(n)] for j in range(m)],[[int(i==j) for i in range(n)] for j in range(n)])
  rc,r=cli(x);self.assertEqual((rc,r["input_covariance_rank"],r["output_covariance_rank"]),(0,16,8))
  x["outputs"]*=2;self.assertEqual(cli(x),(2,{"error":"output_count"}))
  self.assertEqual(cli(b' '*65537,True),(2,{"error":"input_limit"}))
 def test_malformed(self):
  for val in (True,0,"NaN","1e4","1.0000000000001"):
   x=req([[1]],[[1]]);x["outputs"][0]["sensitivities"][0]["value"]=val;self.assertEqual(cli(x),(2,{"error":"invalid_decimal"}))
  x=req([[1]],[[1]]);x["outputs"][0]["sensitivities"]=[];self.assertEqual(cli(x),(2,{"error":"jacobian_shape"}))
  x=req([[1],[1]],[[1]]);x["outputs"][1]["name"]="y0";self.assertEqual(cli(x),(2,{"error":"invalid_name"}))
  self.assertEqual(cli(req([[1]],[]))[0],2)
  self.assertEqual(cli(b'{"inputs":[],"inputs":[]}',True),(2,{"error":"duplicate_json_key"}))
if __name__=="__main__":unittest.main()
