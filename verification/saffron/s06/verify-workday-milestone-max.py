"""Independent maximum-calendar/milestone acceptance of fixed P06 source."""
import csv,datetime as dt,hashlib,io,json,pathlib,sys
root=pathlib.Path(sys.argv[1]);pin="53604f526d381b85f2863152235b551e7b4a44f4f4b676e4703d0daa2cc0f644"
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((root/"workday_milestone_variance.py").read_bytes())==pin
sys.path.insert(0,str(root.resolve()))
from workday_milestone_variance import evaluate
def run(name,lo,week,indices):
    hi=lo+dt.timedelta(days=3660);holidays={lo+dt.timedelta(days=i) for i in indices}
    def day(n):return lo+dt.timedelta(days=n)
    def work(d):return d.isoweekday() in week and d not in holidays
    pairs=[(0,3660),(3660,0),(3660,3660),(0,0)]
    pairs += [(i*37%3661,i*113%3661) for i in range(508)]
    a={"start":str(lo),"end":str(hi),"weekdays":week,"holidays":list(map(str,sorted(holidays))),"milestones":[{"id":"M"+str(k),"baseline":str(day(i)),"revised":str(day(j))} for k,(i,j) in enumerate(pairs)]}
    d=evaluate(a);assert len(d["milestones"])==512
    expected=[]
    for k,(i,j) in enumerate(pairs):
        sign=-1 if j<i else 1
        count=sign*sum(work(day(n)) for n in range(min(i,j)+1,max(i,j)+1))
        expected.append({"id":"M"+str(k),"baseline":str(day(i)),"revised":str(day(j)),"civil_days":j-i,"workdays":count,"baseline_workday":work(day(i)),"revised_workday":work(day(j))})
    assert d["milestones"]==expected
    csv_rows=list(csv.DictReader(io.StringIO(d["csv"],newline=""),strict=True))
    assert csv_rows==[{k:str(v) for k,v in row.items()} for row in expected]
    assert expected[0]["workdays"]==-expected[1]["workdays"]
    return {"case":name,"start":str(lo),"end":str(hi),"holiday_count":len(holidays),"rows":512,"first_interval_workdays":expected[0]["workdays"],"input_sha256":sha(json.dumps(a,sort_keys=True).encode()),"receipt_sha256":sha(json.dumps(d,sort_keys=True).encode()),"all_counts_and_csv_exact":True},a
results=[]
for name,lo,week,indices in [("all_closed_max_date",dt.date.max-dt.timedelta(days=3660),list(range(1,8)),range(3661)),("sparse_at_date_min",dt.date.min,[7],range(0,3661,17))]:
    r,a=run(name,lo,week,indices);results.append(r)
bad=dict(a,milestones=a["milestones"]+[{"id":"extra","baseline":a["start"],"revised":a["end"]}])
try:evaluate(bad)
except ValueError as exc:refusal=str(exc)
else:raise AssertionError("513 rows accepted")
print(json.dumps({"scope":"actual isolated fixed source, independent per-day enumeration; no calendar or host action","source_ref":"9e0fd01af328ec8f2f7183e2744d30267b6c549d","source_sha256":pin,"python":sys.version.split()[0],"results":results,"refusal_513_milestones":refusal},sort_keys=True,indent=2))
