"""Independent native v33 abstract count comparison on both local transports."""
import json,pathlib,sys,subprocess,random
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_category_count_compare";rng=random.Random(3301)
cases=[];refs=[];fields=0
for i,n in enumerate([1,2,3,4,8,16,24,32,48,64,96,128]):
 k=[f"c{j}" for j in range(n)]
 a=[rng.randrange(1,10**23) if i>8 else rng.randrange(0,20) for j in k]
 b=[rng.randrange(1,10**23) if i>8 else rng.randrange(0,20) for j in k]
 if i==0:a,b=[1],[2]
 if i==1:a,b=[1,0],[0,2]
 if i==2:a,b=[1,2,3],[2,4,6]
 if not sum(a):a[0]=1
 if not sum(b):b[-1]=1
 cases.append(dict(categories=k,left=dict(zip(k,map(str,a))),right=dict(zip(k,map(str,b)))));refs.append((k,a,b))
def check(r,e):
 global fields
 k,a,b=e;A,B=sum(a),sum(b);den=A*B;delta=[v*A-u*B for u,v in zip(a,b)];ov=(A+B-sum(abs(u-v) for u,v in zip(a,b)))//2;un=A+B-ov;tv=F(sum(map(abs,delta)),2*den)
 exp=dict(left_total=str(A),right_total=str(B),raw_overlap=str(ov),raw_union_mass=str(un),raw_jaccard=str(F(ov,un)),total_variation=str(tv),share_overlap=str(1-tv),float_count_collision=len(set(map(float,a+b)))<len(set(a+b)))
 assert all(r[z]==v for z,v in exp.items());fields+=len(exp)
 assert len(r["bins"])==len(k)
 for i,z in enumerate(r["bins"]):
  exp=dict(id=k[i],left_count=str(a[i]),right_count=str(b[i]),left_share=str(F(a[i],A)),right_share=str(F(b[i],B)),count_difference=str(b[i]-a[i]),share_difference=str(F(delta[i],den)))
  assert z==exp;fields+=7
bad=[dict(cases[0],left={}),dict(cases[0],right={"c0":"0"}),dict(cases[0],left={"c0":"1"*25}),dict(cases[0],categories=["c0","c0"])]
out=[]
for a,e in zip(cases,refs):
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(r.stdout);check(x,e);out.append(x)
for a in bad:
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]+[{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}} for i,a in enumerate(cases+bad,2)]
r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=90,check=True);z=list(map(json.loads,r.stdout.splitlines()));assert z[0]["result"]["serverInfo"]["version"]=="33.0.0" and len(z)==len(q)
for i,r in enumerate(z[1:]):
 if i<len(cases):
  x=json.loads(r["result"]["content"][0]["text"]);check(x,refs[i]);assert x==out[i]
 else:assert r["error"]["code"]==-32602
print(json.dumps(dict(workloads=len(cases),category_rows=sum(len(x[0]) for x in refs),positive=2*len(cases),refusals=2*len(bad),exact_fields=fields,exact_transport_parity=True)))
