"""Independent sparse abstract category counts coverage reference."""
import json,subprocess,sys,pathlib,random,hashlib
from fractions import Fraction as F
r=pathlib.Path(sys.argv[1]).resolve()
for line in (r/"README.md").read_text().splitlines():
 if "  " in line and len(line.split("  ",1)[0])==64:
  h,n=line.split("  ",1);assert hashlib.sha256((r/n).read_bytes()).hexdigest()==h
base=[sys.executable,"-B",str(r/"histogram_coverage.py")]
x=subprocess.run(base,input=(r/"example.json").read_text(),capture_output=True,text=True,check=True)
assert json.loads(x.stdout)==json.loads((r/"example.expected.json").read_text())
rng=random.Random(855);fields=0;cases=0
for n in [1,2,4,8,16,32,64,128]:
 for trial in range(8):
  k=[f"c{i}" for i in range(n)];d=dict(categories=k,left={},right={});st={}
  for side in ("left","right"):
   st[side]={}
   for i,c in enumerate(k):
    state=(["observed"]*8 if trial==0 else ["absent","null","blank","invalid","observed","observed","observed","observed"])[(i+trial+(side=="right")*2)%8]
    v=rng.randrange(0,10**22) if trial==7 else rng.randrange(0,10)
    if trial==1 and i==0:state="observed";v=0
    if state!="absent":d[side][c]={"null":None,"blank":" ","invalid":False,"observed":str(v)}[state]
    st[side][c]=(state,v if state=="observed" else None)
  z=json.loads(subprocess.run(base,input=json.dumps(d),capture_output=True,text=True,check=True,timeout=10).stdout);cases+=1
  for side in ("left","right"):
   good=[v for s,v in st[side].values() if s=="observed"]
   assert z[side]==dict(declared=n,observed=len(good),coverage=str(F(len(good),n)),observed_total=str(sum(good)) if good else None,full_total=str(sum(good)) if len(good)==n else None);fields+=5
  for c,row in zip(k,z["rows"]):
   assert row["id"]==c;fields+=1
   for side in ("left","right"):
    s,v=st[side][c];ex={"state":s}
    if s!="absent":ex["raw"]=d[side][c]
    if s=="observed":ex["exact"]=str(v)
    assert row[side]==ex;fields+=len(ex)
  paired=[c for c in k if st["left"][c][0]==st["right"][c][0]=="observed"];assert z["paired"]==len(paired) and z["paired_fraction"]==str(F(len(paired),n));fields+=2
  a=[st["left"][c][1] for c in paired];b=[st["right"][c][1] for c in paired];A,B=sum(a),sum(b);complete=len(paired)==n
  if A and B:
   status="complete" if complete else "unknown_incomplete";assert z["status"]==status and (z["known"]==z["full"] if complete else z["full"] is None)
   ov=sum(min(x,y) for x,y in zip(a,b));un=sum(max(x,y) for x,y in zip(a,b));tv=F(sum(abs(x*B-y*A) for x,y in zip(a,b)),2*A*B)
   assert z["known"]["total_variation"]==str(tv) and z["known"]["raw_jaccard"]==str(F(ov,un)) and z["known"]["left_total"]==str(A) and z["known"]["right_total"]==str(B);fields+=6
  else:assert z["status"]==("invalid_zero_total" if complete else "insufficient_paired_counts") and z["full"] is None and z["known"] is None;fields+=3
good=dict(categories=["a"],left={"a":"1"},right={"a":"1"})
bad=[dict(good,left={"b":"1"}),dict(good,right=[]),dict(good,categories=["a","a"]),dict(good,categories=["x"]*129),dict(good,categories=["../x"])]
for d in bad:
 x=subprocess.run(base,input=json.dumps(d),capture_output=True,text=True);assert x.returncode==2 and not x.stdout
x=subprocess.run(base,input='{"categories":["a"],"left":{"a":"1","a":"2"},"right":{"a":"1"}}',capture_output=True,text=True);assert x.returncode==2 and not x.stdout
print(json.dumps(dict(workloads=cases,exact_fields=fields,refusals=len(bad)+1,sample_exact=True,source_hashes=5)))
