"""Independent exact ordinary abstract category count reference."""
import json,subprocess,sys,pathlib,random,hashlib
from fractions import Fraction as F
r=pathlib.Path(sys.argv[1]).resolve()
for line in (r/"README.md").read_text().splitlines():
 if "  " in line and len(line.split("  ",1)[0])==64:
  h,n=line.split("  ",1);assert hashlib.sha256((r/n).read_bytes()).hexdigest()==h
base=[sys.executable,"-I","-B",str(r/"histogram_compare.py")]
example=subprocess.run(base,input=(r/"example.json").read_text(),capture_output=True,text=True,check=True)
assert json.loads(example.stdout)==json.loads((r/"example.expected.json").read_text())
rng=random.Random(853);fields=0;cases=[]
for n in [1,2,4,8,16,32,64,128]:
 for trial in range(8):
  k=[f"c{i}" for i in range(n)]
  a=[rng.randrange(0,10**24 if trial>=5 else 100) for i in k]
  b=[rng.randrange(0,10**24 if trial>=5 else 100) for i in k]
  if trial==0:a,b=[1]*n,[3]*n
  if trial==1 and n>1:a,b=[1]+[0]*(n-1),[0]*(n-1)+[2]
  if not sum(a):a[0]=1
  if not sum(b):b[-1]=1
  cases.append((k,a,b))
for k,a,b in cases:
 d=dict(categories=k,left=dict(zip(k,map(str,a))),right=dict(zip(k,map(str,b))))
 x=json.loads(subprocess.run(base,input=json.dumps(d),capture_output=True,text=True,check=True,timeout=10).stdout)
 A,B=sum(a),sum(b);den=A*B;delta=[v*A-u*B for u,v in zip(a,b)]
 overlap=(A+B-sum(abs(u-v) for u,v in zip(a,b)))//2
 union=A+B-overlap;tv=F(sum(map(abs,delta)),2*den)
 exp=dict(left_total=str(A),right_total=str(B),raw_overlap=str(overlap),raw_union_mass=str(union),raw_jaccard=str(F(overlap,union)),total_variation=str(tv),share_overlap=str(1-tv),float_count_collision=len(set(map(float,a+b)))<len(set(a+b)))
 assert all(x[z]==v for z,v in exp.items());fields+=len(exp)
 assert len(x["bins"])==len(k)
 for i,z in enumerate(x["bins"]):
  exp=dict(id=k[i],left_count=str(a[i]),right_count=str(b[i]),left_share=str(F(a[i],A)),right_share=str(F(b[i],B)),count_difference=str(b[i]-a[i]),share_difference=str(F(delta[i],den)))
  assert z==exp;fields+=7
good=dict(categories=["a"],left={"a":"1"},right={"a":"1"})
bad=[dict(good,left={}),dict(good,right={"a":"0"}),dict(good,left={"a":True}),dict(good,left={"a":"01"}),dict(good,left={"a":"1"*25}),dict(good,categories=["a","a"]),dict(good,right={"a":"1","b":"3"}),dict(good,categories=["../x"])]
for d in bad:
 x=subprocess.run(base,input=json.dumps(d),capture_output=True,text=True);assert x.returncode==2 and not x.stdout
x=subprocess.run(base,input='{"categories":["a"],"left":{"a":"1","a":"2"},"right":{"a":"1"}}',capture_output=True,text=True);assert x.returncode==2 and not x.stdout
print(json.dumps(dict(workloads=len(cases),exact_fields=fields,refusals=len(bad)+1,sample_exact=True,source_hashes=4)))
