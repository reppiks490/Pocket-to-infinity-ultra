"""Independent per-day exact max-envelope qualification for adopted v10 source."""
import hashlib,json
from datetime import date,timedelta
from pathlib import Path
p=Path(__file__).with_name("saffron_date_coverage.py")
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=="d476233348d4c4e22bbf628dd996d4a884751cba8e8a9da0412c630af6b5bc0d"
from saffron_date_coverage import evaluate
start=date(1996,1,1)
def fixture(days,n):
    spans=[]
    for i in range(n):
        first=start+timedelta(days=i*59-25)
        last=first+timedelta(days=38+(i%5)*17)
        spans.append({"id":f"id{i:02d}","start":first.isoformat(),"end":last.isoformat()})
    return {"start":start.isoformat(),"end":(start+timedelta(days=days)).isoformat(),"spans":spans}
def encode(x):return json.dumps(x,separators=(",",":"),sort_keys=True).encode()
payload=fixture(3660,64);raw=encode(payload);actual=evaluate(raw)
expected=[];covered=overlap=bad_inclusive=0
span_dates=[(s["id"],date.fromisoformat(s["start"]),date.fromisoformat(s["end"])) for s in payload["spans"]]
for i in range(3660):
    d=start+timedelta(days=i);d2=d+timedelta(days=1)
    ids=sorted(name for name,lo,hi in span_dates if lo<=d<hi)
    covered+=bool(ids);overlap+=len(ids)>1
    bad_inclusive+=bool([name for name,lo,hi in span_dates if lo<=d<=hi])
    if expected and expected[-1]["ids"]==ids:expected[-1]["end"]=d2.isoformat();expected[-1]["days"]+=1
    else:expected.append({"start":d.isoformat(),"end":d2.isoformat(),"days":1,"ids":ids})
assert actual["segments"]==expected
assert actual["covered_days"]==covered and actual["overlap_days"]==overlap
assert actual["uncovered_days"]==3660-covered
assert bad_inclusive!=covered
reverse=payload|{"spans":payload["spans"][::-1]}
assert evaluate(encode(reverse))["segments"]==expected
refusals=[]
for days,n in [(3661,64),(3660,65)]:
    try:evaluate(encode(fixture(days,n)))
    except ValueError:refusals.append({"days":days,"spans":n,"refused":True})
    else:raise AssertionError("max envelope exceeded")
print(json.dumps({"grade":"actual isolated reviewed adopted direct source, not native transport","source_sha256":sha(p.read_bytes()),
 "input_sha256":sha(raw),"horizon_days":3660,"spans":64,"segment_count":len(expected),"covered_days":covered,
 "overlap_days":overlap,"uncovered_days":3660-covered,"inclusive_mutant_covered_days":bad_inclusive,
 "segments_exact":True,"permutation_exact":True,"refusals":refusals,
 "segments_sha256":sha(encode(expected))},indent=2,sort_keys=True))
