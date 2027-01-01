"""Independent typed abstract count CSV reference and exact readback."""
import csv,io,json,subprocess,sys,pathlib,random,hashlib
from fractions import Fraction as F
r=pathlib.Path(sys.argv[1]).resolve()
for line in (r/"README.md").read_text().splitlines():
 if "  " in line and len(line.split("  ",1)[0])==64:
  h,n=line.split("  ",1);assert hashlib.sha256((r/n).read_bytes()).hexdigest()==h
base=[sys.executable,"-B",str(r/"histogram_csv.py")]
x=subprocess.run(base,input=(r/"example.json").read_bytes(),capture_output=True,check=True)
assert x.stdout==(r/"example.csv").read_bytes()
rng=random.Random(858);fields=0;cases=0
for n in [1,2,4,8,16,32,64,128]:
 for trial in range(8):
  k=[f"c{i}" for i in range(n)];d=dict(categories=k,left={},right={});st={}
  for side in ("left","right"):
   st[side]={}
   for i,c in enumerate(k):
    s="observed" if trial==0 else ["absent","null","blank","invalid","observed","observed","observed","observed"][(i+trial+(side=="right")*2)%8]
    v=rng.randrange(0,10**22) if trial==7 else rng.randrange(0,10)
    if s!="absent":d[side][c]={"null":None,"blank":" ","invalid":"=literal,雪","observed":str(v)}[s]
    st[side][c]=(s,v if s=="observed" else None)
  raw=subprocess.run(base,input=json.dumps(d).encode(),capture_output=True,check=True,timeout=10).stdout
  reader=csv.DictReader(io.StringIO(raw.decode(),newline=""));z=list(reader);assert reader.fieldnames=="kind scope id side left_state left_raw left_count right_state right_raw right_count left_share right_share count_difference share_difference metric metric_value".split() and len(z)<=148 and raw.endswith(b"\r\n");cases+=1;fields+=16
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
  summaries={v["metric"]:v["metric_value"] for v in z if v["kind"]=="summary"}
  if ok:
   ov=sum(min(x,y) for x,y in zip(a,b));un=sum(max(x,y) for x,y in zip(a,b));tv=F(sum(abs(x*B-y*A) for x,y in zip(a,b)),2*A*B)
   assert summaries==dict(left_total=str(A),right_total=str(B),raw_overlap=str(ov),raw_union_mass=str(un),raw_jaccard=str(F(ov,un)),total_variation=str(tv),share_overlap=str(1-tv));fields+=7
  else:assert not summaries
good=dict(categories=["a"],left={"a":"1"},right={"a":"1"})
bad=[dict(good,left={"b":"1"}),dict(good,right=[]),dict(good,categories=["a","a"]),dict(good,categories=["x"]*129),dict(good,categories=["../x"])]
for d in bad:
 x=subprocess.run(base,input=json.dumps(d).encode(),capture_output=True);assert x.returncode==2 and not x.stdout
x=subprocess.run(base,input=b'{"categories":["a"],"left":{"a":"1","a":"2"},"right":{"a":"1"}}',capture_output=True);assert x.returncode==2 and not x.stdout
print(json.dumps(dict(workloads=cases,exact_fields=fields,refusals=len(bad)+1,sample_exact=True,source_hashes=6)))
