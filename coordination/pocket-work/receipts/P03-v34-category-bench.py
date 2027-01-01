"""Independent native v34 sparse abstract count coverage on both local transports."""
import json,pathlib,sys,subprocess,random
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="math.abstract_category_count_coverage";rng=random.Random(3301)
cases=[];refs=[];fields=0
for i,n in enumerate([1,2,3,4,8,16,24,32,48,64,96,128]):
 k=[f"c{j}" for j in range(n)];d=dict(categories=k,left={},right={});st={}
 for side in ("left","right"):
  st[side]={}
  for j,c in enumerate(k):
   s="observed" if i==11 else ["absent","null","blank","invalid","observed","observed","observed","observed"][(j+i+(side=="right")*2)%8]
   v=rng.randrange(0,10**22) if i>8 else rng.randrange(0,20)
   if s!="absent":d[side][c]={"null":None,"blank":" ","invalid":False,"observed":str(v)}[s]
   st[side][c]=(s,v if s=="observed" else None)
 cases.append(d);refs.append((k,d,st))
def check(r,e):
 global fields
 k,d,st=e;n=len(k)
 for side in ("left","right"):
  good=[v for s,v in st[side].values() if s=="observed"]
  assert r[side]==dict(declared=n,observed=len(good),coverage=str(F(len(good),n)),observed_total=str(sum(good)) if good else None,full_total=str(sum(good)) if len(good)==n else None);fields+=5
 for c,row in zip(k,r["rows"]):
  assert row["id"]==c;fields+=1
  for side in ("left","right"):
   s,v=st[side][c];ex={"state":s}
   if s!="absent":ex["raw"]=d[side][c]
   if s=="observed":ex["exact"]=str(v)
   assert row[side]==ex;fields+=len(ex)
 p=[c for c in k if st["left"][c][0]==st["right"][c][0]=="observed"];assert r["paired"]==len(p) and r["paired_fraction"]==str(F(len(p),n));fields+=2
 a=[st["left"][c][1] for c in p];b=[st["right"][c][1] for c in p];A,B=sum(a),sum(b);full=len(p)==n
 if A and B:
  assert r["status"]==("complete" if full else "unknown_incomplete") and (r["known"]==r["full"] if full else r["full"] is None)
  ov=sum(min(x,y) for x,y in zip(a,b));un=sum(max(x,y) for x,y in zip(a,b));tv=F(sum(abs(x*B-y*A) for x,y in zip(a,b)),2*A*B)
  assert r["known"]["total_variation"]==str(tv) and r["known"]["raw_jaccard"]==str(F(ov,un)) and r["known"]["left_total"]==str(A) and r["known"]["right_total"]==str(B);fields+=6
 else:assert r["status"]==("invalid_zero_total" if full else "insufficient_paired_counts") and r["full"] is None and r["known"] is None;fields+=3
bad=[dict(cases[0],left={"bad":"1"}),dict(cases[0],right=[]),dict(cases[0],left={"c0":[1]}),dict(cases[0],categories=["c0","c0"])]
out=[]
for a,e in zip(cases,refs):
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(r.stdout);check(x,e);out.append(x)
for a in bad:
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]+[{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}} for i,a in enumerate(cases+bad,2)]
r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=90,check=True);z=list(map(json.loads,r.stdout.splitlines()));assert z[0]["result"]["serverInfo"]["version"]=="34.0.0" and len(z)==len(q)
for i,r in enumerate(z[1:]):
 if i<len(cases):
  x=json.loads(r["result"]["content"][0]["text"]);check(x,refs[i]);assert x==out[i]
 else:assert r["error"]["code"]==-32602
print(json.dumps(dict(workloads=len(cases),category_rows=sum(len(x[0]) for x in refs),positive=2*len(cases),refusals=2*len(bad),exact_fields=fields,exact_transport_parity=True)))
