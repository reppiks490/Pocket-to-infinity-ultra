import csv,hashlib,io,json,pathlib,statistics,subprocess,sys,time
from fractions import Fraction
from datetime import date,timedelta
from collections import Counter
base=[sys.executable,"-I","-B",str(pathlib.Path(__file__).resolve().parents[3]/"portable_pepe/native_data/native_data.py")]
R="math.rational_weighted_influence";C="project.civil_coverage_capacity";V="data.civil_coverage_csv_roundtrip";D="project.civil_date_coverage"
def run(name,inp,mode,refuse=False):
 args={"json_text":json.dumps(inp,ensure_ascii=False,separators=(",",":"))}
 t=time.perf_counter()
 if mode=="cli":
  p=subprocess.run(base+["call",name],input=json.dumps(args,ensure_ascii=False),text=True,capture_output=True,timeout=15)
  if refuse:assert p.returncode and not p.stdout;return None,time.perf_counter()-t
  assert not p.returncode,p.stderr;r=json.loads(p.stdout)
 else:
  p=subprocess.run(base+["mcp"],input=json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":name,"arguments":args}},ensure_ascii=False)+"\n",text=True,capture_output=True,check=True,timeout=15)
  r=json.loads(p.stdout)
  if refuse:assert r["error"]["code"]==-32602;return None,time.perf_counter()-t
  r=json.loads(r["result"]["content"][0]["text"])
 return r,time.perf_counter()-t
def canonical(r):return hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
s=date(2024,1,1);day=lambda i:(s+timedelta(days=i)).isoformat()
spans=[{"id":f'項目-{i:02d}, "é"','start':day(i),'end':day(i+64)} for i in range(64)]
inp={"start":day(0),"end":day(130),"spans":spans}
daily=[sorted(x["id"] for x in spans if x["start"]<=day(i)<x["end"]) for i in range(130)]
rows=[{"id":f"α{i:02d}","value":f"{i-32}/18","weight":f"{i%5}/7"} for i in range(64)]
v=[Fraction(x["value"]) for x in rows];w=[Fraction(x["weight"]) for x in rows];t=sum(w);mean=sum(a*b for a,b in zip(v,w))/t
def fixture(k):
 ids=[f"id{i:02d}"+"🙂"*k for i in range(24)];seq=[[x for j,x in enumerate(ids) if j<=i<j+24] for i in range(48)];seg=[]
 for i,ids in enumerate(seq):
  if seg and seg[-1]["ids"]==ids:seg[-1]["end"]=day(i+1);seg[-1]["days"]+=1
  else:seg.append({"start":day(i),"end":day(i+1),"days":1,"ids":ids})
 cov=sum(bool(x) for x in seq);return {"schema":"saffron-date-coverage-v1","input_sha256":"a"*64,"days":len(seq),"covered_days":cov,"overlap_days":sum(len(x)>1 for x in seq),"uncovered_days":len(seq)-cov,"segments":seg,"convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"}
def csvcheck(r,d):
 b=r["csv"].encode();assert len(b)==r["bytes"] and hashlib.sha256(b).hexdigest()==r["sha256"]
 a=list(csv.reader(io.StringIO(r["csv"],newline=""),strict=True));assert a[0]==["start","end","days","active_ids_json","source_input_sha256"]
 assert [{"start":x[0],"end":x[1],"days":int(x[2]),"ids":json.loads(x[3])} for x in a[1:]]==d["segments"]
 assert all(x[4]==d["input_sha256"] for x in a[1:])
def assert_len(r):assert r["bytes"]==260883
results=[];times={};neg=0
for mode in ["cli","stdio"]:
 times[mode]=[];hashes=[]
 def check(n,a,validator):
  r,elapsed=run(n,a,mode);validator(r);times[mode].append(elapsed);hashes.append(canonical(r));return r
 def rcheck(r):
  assert Fraction(r["weighted_mean"])==mean and Fraction(r["effective_sample_size"])==t*t/sum(x*x for x in w)
  for i,o in enumerate(r["observations"]):
   rem=t-w[i];assert Fraction(o["leave_one_out_mean"])==(mean*t-v[i]*w[i])/rem
 check(R,{"observations":rows},rcheck)
 d=check(D,inp,lambda r: (r["covered_days"],r["overlap_days"],r["uncovered_days"])==(127,125,3) or (_ for _ in ()).throw(AssertionError()))
 def capcheck(r):
  per=Counter(k for a in daily for k in a);hist=Counter(map(len,daily));assert r["assignment_days"]==4096 and r["peak_active"]==64
  assert r["active_day_histogram"]==[{"active":k,"days":v} for k,v in sorted(hist.items())] and r["per_id_days"]==[{"id":k,"days":v} for k,v in sorted(per.items())]
  assert Fraction(r["average_active_covered"])==Fraction(4096,127)
 check(C,d,capcheck)
 check(V,d,lambda r:csvcheck(r,d))
 near=fixture(109);check(V,near,lambda r: (csvcheck(r,near),assert_len(r)) )
 zero={"schema":"saffron-date-coverage-v1","input_sha256":"f"*64,"days":1,"covered_days":0,"overlap_days":0,"uncovered_days":1,"segments":[{"start":day(0),"end":day(1),"days":1,"ids":[]}],"convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"}
 check(C,zero,lambda r: (r["assignment_days"]==0 and r["average_active_covered"] is None) or (_ for _ in ()).throw(AssertionError()))
 for name,bad in [(R,{"observations":[{"id":"a","value":"1/0","weight":"1"}]}),(C,dict(d,overlap_days=True)),(V,fixture(110)),(V,fixture(111))]:
  run(name,bad,mode,True);neg+=1
 results.append(hashes)
assert results[0]==results[1]
result={"native_commit":"505245e02cac6c63a8cb5629fd44a637975507a8","source_files":73,"method_count":60,"positive_fresh_process_calls":12,"expected_refusals":neg,"cases":["64-row exact rational weighted influence","64-span overlapping civil date producer","capacity worksheet actual producer","typed CSV roundtrip actual producer","near-cap Unicode CSV","zero-coverage capacity"],"exact_cli_stdio_receipts":results[0],"cold_median_ms":{k:round(statistics.median(v)*1000,2) for k,v in times.items()},"scope":"Fixed synthetic local workload only; no external model, live app or installed host."}
print(json.dumps(result))
