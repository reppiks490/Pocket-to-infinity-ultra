"""Independent native v35 literal sparse abstract count CSV on both local transports."""
import csv,io,hashlib,json,pathlib,sys,subprocess,random
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())];name="data.abstract_category_count_coverage_csv";rng=random.Random(3301)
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
 k,d,st=e;n=len(k);raw=r["csv"].encode();assert hashlib.sha256(raw).hexdigest()==r["sha256"] and len(raw)==r["bytes"]
 reader=csv.DictReader(io.StringIO(r["csv"],newline=""));z=list(reader);assert reader.fieldnames=="kind scope id side left_state left_raw left_count right_state right_raw right_count left_share right_share count_difference share_difference metric metric_value".split() and len(z)<=148;fields+=18
 for side in ("left","right"):
  good=[v for s,v in st[side].values() if s=="observed"];cov={v["metric"]:v["metric_value"] for v in z if v["kind"]=="coverage" and v["side"]==side}
  assert cov==dict(declared=str(n),observed=str(len(good)),coverage=str(F(len(good),n)),observed_total=str(sum(good)) if good else "",full_total=str(sum(good)) if len(good)==n else "");fields+=5
 p=[c for c in k if st["left"][c][0]==st["right"][c][0]=="observed"];cov={v["metric"]:v["metric_value"] for v in z if v["kind"]=="coverage" and not v["side"]};assert cov==dict(paired=str(len(p)),paired_fraction=str(F(len(p),n)));fields+=2
 a=[st["left"][c][1] for c in p];b=[st["right"][c][1] for c in p];A,B=sum(a),sum(b);full=len(p)==n;ok=bool(A and B);scope="complete" if full and ok else "known_subset" if ok else "unavailable"
 status=("complete" if full else "unknown_incomplete") if ok else ("invalid_zero_total" if full else "insufficient_paired_counts");assert z[0]["scope"]==status
 for c,row in zip(k,[v for v in z if v["kind"]=="category"]):
  assert row["id"]==c;fields+=1
  for side in ("left","right"):
   s,v=st[side][c];assert row[side+"_state"]==s and row[side+"_raw"]==("json:"+json.dumps(d[side][c],ensure_ascii=False) if s!="absent" else "") and row[side+"_count"]==(str(v) if s=="observed" else "");fields+=3
  if ok and c in p:
   x,y=st["left"][c][1],st["right"][c][1];assert row["scope"]==scope and row["left_share"]==str(F(x,A)) and row["right_share"]==str(F(y,B)) and row["count_difference"]==str(y-x) and row["share_difference"]==str(F(y,B)-F(x,A));fields+=5
  else:assert row["scope"]=="unavailable" and all(row[v]=="" for v in ("left_share","right_share","count_difference","share_difference"));fields+=5
bad=[dict(cases[0],left={"bad":"1"}),dict(cases[0],right=[]),dict(cases[0],left={"c0":[1]}),dict(cases[0],categories=["c0","c0"])]
out=[]
for a,e in zip(cases,refs):
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30,check=True);x=json.loads(r.stdout);check(x,e);out.append(x)
for a in bad:
 r=subprocess.run(base+["call",name],input=json.dumps(a),capture_output=True,text=True,timeout=30);assert r.returncode and not r.stdout
q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}]+[{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":a}} for i,a in enumerate(cases+bad,2)]
r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=90,check=True);z=list(map(json.loads,r.stdout.splitlines()));assert z[0]["result"]["serverInfo"]["version"]=="35.0.0" and len(z)==len(q)
for i,r in enumerate(z[1:]):
 if i<len(cases):
  x=json.loads(r["result"]["content"][0]["text"]);check(x,refs[i]);assert x==out[i]
 else:assert r["error"]["code"]==-32602
print(json.dumps(dict(workloads=len(cases),category_rows=sum(len(x[0]) for x in refs),positive=2*len(cases),refusals=2*len(bad),exact_fields=fields,exact_transport_parity=True)))
