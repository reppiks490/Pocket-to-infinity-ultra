"""Independent bounded synthetic reference checks of exact candidate #469."""
from collections import Counter
from datetime import date,timedelta
from fractions import Fraction as F
import csv,hashlib,io,json,random
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]/"portable_pepe/native_candidates/direct_adapters"
PINS={'direct_adapters.py': '5d813dbfa710098ec40480f93bf57906cba7f5d727e3e3e45dd84526b81e3743', 'saffron_compact_coverage.py': '52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a', 'saffron_weighted_influence.py': 'b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4', 'saffron_coverage_csv.py': '4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60', 'saffron_coverage_import.py': 'b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23'}
for n,h in PINS.items():
    p=ROOT/n;assert p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==h
sys.path.insert(0,str(ROOT))
from direct_adapters import rational_influence,capacity_worksheet,coverage_roundtrip_csv
rng=random.Random(94121)
def raw(x):return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()
nrat=ncap=ncsv=ref=0
for i in range(128):
 n=64 if i==127 else rng.randrange(1,65)
 rows=[{"id":f"λ{j:02d}","value":f"{rng.randrange(-500,501)}/{rng.choice([2,3,5,7,11,18])}","weight":f"{rng.randrange(10)}/{rng.choice([3,5,7,11])}"} for j in range(n)]
 rows[0]["weight"]="1/11";inp=raw({"observations":rows});d=rational_influence(inp);v=[F(x["value"]) for x in rows];w=[F(x["weight"]) for x in rows];total=sum(w);mean=sum(x*y for x,y in zip(v,w))/total
 assert F(d["weighted_mean"])==mean and F(d["total_weight"])==total
 assert F(d["effective_sample_size"])==total*total/sum(x*x for x in w)
 assert d["input_sha256"]==hashlib.sha256(inp).hexdigest()
 mags=[]
 for j,obs in enumerate(d["observations"]):
  others=[k for k in range(n) if k!=j];rem=sum(w[k] for k in others)
  loo=sum(v[k]*w[k] for k in others)/rem if rem else None
  assert obs["leave_one_out_mean"]==(str(loo) if loo is not None else None)
  assert obs["delta"]==(str(loo-mean) if loo is not None else None)
  assert F(obs["weight_share"])==w[j]/total
  if w[j] and loo is not None:mags.append((rows[j]["id"],abs(loo-mean)))
 peak=max((x[1] for x in mags),default=None);assert d["most_influential_ids"]==[x[0] for x in mags if x[1]==peak]
 nrat+=1
def coverage(seq):
 start=date(2024,2,1);day=lambda i:(start+timedelta(days=i)).isoformat()
 seg=[]
 for i,ids in enumerate(seq):
  if seg and seg[-1]["ids"]==ids:seg[-1]["end"]=day(i+1);seg[-1]["days"]+=1
  else:seg.append({"start":day(i),"end":day(i+1),"days":1,"ids":ids})
 cov=sum(bool(x) for x in seq);ov=sum(len(x)>1 for x in seq)
 return {"schema":"saffron-date-coverage-v1","input_sha256":"e"*64,"days":len(seq),"covered_days":cov,"overlap_days":ov,"uncovered_days":len(seq)-cov,"segments":seg,"convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"}
for i in range(128):
 h=rng.randrange(1,130);n=rng.randrange(0,65);spans=[]
 for j in range(n):
  a=rng.randrange(h);spans.append((f'項目,{j:02d} "é" 😀',a,rng.randrange(a+1,h+1)))
 seq=[sorted(k for k,a,b in spans if a<=j<b) for j in range(h)];req=coverage(seq);inp=raw(req);d=capacity_worksheet(inp)
 hist=Counter(len(x) for x in seq);per=Counter(k for x in seq for k in x);assign=sum(len(x) for x in seq);cov=sum(bool(x) for x in seq)
 assert (d["assignment_days"],d["peak_active"],d["covered_days"],d["overlap_days"])==(assign,max(hist),cov,sum(len(x)>1 for x in seq))
 assert d["active_day_histogram"]==[{"active":k,"days":v} for k,v in sorted(hist.items())] and d["per_id_days"]==[{"id":k,"days":v} for k,v in sorted(per.items())]
 assert F(d["average_active_all"])==F(assign,h) and d["average_active_covered"]==(str(F(assign,cov)) if cov else None);assert d["receipt_sha256"]==hashlib.sha256(inp).hexdigest()
 ncap+=1
 c=coverage_roundtrip_csv(inp);rows=list(csv.reader(io.StringIO(c.decode("utf8"),newline=""),strict=True));assert rows[0]==["start","end","days","active_ids_json","source_input_sha256"]
 rebuilt=[{"start":x[0],"end":x[1],"days":int(x[2]),"ids":json.loads(x[3])} for x in rows[1:]]
 assert rebuilt==req["segments"] and all(x[4]==req["input_sha256"] for x in rows[1:]);ncsv+=1
def expect(fn,b):
 global ref
 try:fn(b)
 except (ValueError,UnicodeError,RecursionError,OverflowError):ref+=1;return
 raise AssertionError("Expected refusal")
for x in ["1/0","1e99","1/-1","1/2/3",True]:
 expect(rational_influence,raw({"observations":[{"id":"a","value":x,"weight":"1"}]}))
expect(rational_influence,raw({"observations":[{"id":"a","value":"1","weight":"0"}]}))
expect(rational_influence,raw({"observations":[{"id":"a","value":"1/999999999999999989","weight":"1"},{"id":"b","value":"1/999999999999999937","weight":"1"}]}))
expect(rational_influence,b'{"observations":[],"observations":[]}')
for fn in (capacity_worksheet,coverage_roundtrip_csv):
 for x in [dict(coverage([["a"],[],["a"]])),dict(coverage([["a"]]),days=True),dict(coverage([["a"]]),covered_days=0),dict(coverage([["a"]]),input_sha256="bad")]:expect(fn,raw(x))
 expect(fn,b'\xff')
print(json.dumps({"rational_exact_cases":nrat,"capacity_daily_cases":ncap,"csv_independent_roundtrips":ncsv,"refusals":ref,"seed":94121,"scope":"Fixed reviewed source candidate only; transport integration pending."}))
