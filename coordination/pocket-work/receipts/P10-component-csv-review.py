"""Independent typed CSV artifact review on fictional non-personal components."""
import csv,io,json,hashlib,sys,subprocess
from pathlib import Path
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from score_csv import export,verify
from score_coverage import audit
assert hashlib.sha256((root/"score_csv.py").read_bytes()).hexdigest()=="7c5c5d658e897023f668890f675f024161d28ec94ac36449fc2bdb6e8f1b94de"
assert hashlib.sha256((root/"score_coverage.py").read_bytes()).hexdigest()=="ef751bafb9c961d667b56cadbe1944bf639513cb9eb067ca50113b5f9664c604"
assert hashlib.sha256((root/"score_round.py").read_bytes()).hexdigest()=="1366d051d8b09591711c2c4aba6513b6548fcb9abac5099ebc3eec83ef6e7618"
H="kind id status weight maximum earned_type earned_json percent_exact display_percent meets_exact meets_display rounding_changes_threshold detail_value".split()
def literal(v):return "json:"+json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
def empty(**kwargs):return {k:str(kwargs[k]).lower() if type(kwargs.get(k)) is bool else str(kwargs[k]) if k in kwargs and kwargs[k] is not None else "" for k in H}
def expected(a):
 r=audit(a);s=r["summary"];out=[]
 for k,v in r["policy"].items():out.append(empty(kind="policy",id=k,detail_value=literal(v)))
 for k,v in s.items():
  if k!="observed_score":out.append(empty(kind="summary",id=k,detail_value=literal(v)))
 for k in ("percent_exact","threshold_exact","display_percent","meets_exact","meets_display","rounding_changes_threshold","mode","places"):out.append(empty(kind="observed_score",id=k,detail_value=literal((s["observed_score"] or {}).get(k))))
 digest=hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
 out.append(empty(kind="digest",detail_value="sha256:"+digest))
 for item in r["items"]:
  o=item.get("observation");v=o.get("earned") if o is not None else None
  t="absent" if o is None else "missing" if "earned" not in o else "null" if v is None else {bool:"boolean",str:"text",int:"integer",float:"number"}[type(v)]
  out.append(empty(kind="item",id=item["id"],status=item["status"],weight=item["weight"],maximum=item["maximum"],earned_type=t,earned_json="" if t in ("absent","missing") else literal(v),**{k:(item["score"] or {}).get(k) for k in ("percent_exact","display_percent","meets_exact","meets_display","rounding_changes_threshold")}))
 return out
fields=neg=0;cases=[]
for n in [0,1,500,500,500]:
 items=[dict(id=f"part{i:03}",maximum=20,weight=i+1) for i in range(n)];obs=[]
 for i,x in enumerate(items):
  k=x["id"];v=[None,"",True,3.5,0,17,"=literal,雪🙂\r\n\"x\"",20][(i+len(cases))%8]
  if i%11==0:continue
  o={"id":k}
  if i%11!=1:o["earned"]=v
  obs.append(o)
 cases.append(dict(items=items,observations=obs,threshold_percent="33.333",places=len(cases),mode="half_even"))
for a in cases:
 raw=export(a);reader=csv.DictReader(io.StringIO(raw,newline=""),strict=True);assert reader.fieldnames==H
 rows=list(reader);e=expected(a);assert len(rows)==len(e) and rows==e
 assert raw.endswith("\r\n") and not raw.replace("\r\n","").count("\n")
 assert export(dict(a,items=list(reversed(a["items"])),observations=list(reversed(a["observations"]))))==raw
 fields+=len(rows)*13
 for z in (raw[:-2],raw.replace("\r\n","\n"),raw+"\r\n"):assert not verify(a,z);neg+=1
p=subprocess.run([sys.executable,"-B",str(root/"score_csv.py")],input=(root/"example.json").read_bytes(),capture_output=True,check=True,timeout=10)
assert p.stdout==(root/"example.csv").read_bytes()
print(json.dumps({"source_pr":682,"head":"dd1f39f8477d372738acf1d3f0c1e9646130cad8","cases":len(cases),"fields":fields,"altered_outputs_refused":neg,"cli_exact":True,"scope":"synthetic fictional component data only","source_sha256":hashlib.sha256((root/"score_csv.py").read_bytes()).hexdigest()}))
