import csv,io,itertools,json
from shared_workdays import compare
from datetime import date,timedelta

def cal(id,w,op=(),cl=()):
    return {"id":id,"weekdays":list(w),"open":list(op),"closed":list(cl)}

def run():
    positives=refusals=0
    a={"start":"2024-02-26","end":"2024-03-03","calendars":[cal("design",[1,2,3,4,5],["2024-03-02"],["2024-02-29"]),cal("print",[2,3,4,5,6],[],["2024-03-01"])]}
    r=compare(a)
    assert r["shared_dates"]==["2024-02-27","2024-02-28","2024-03-02"]
    assert r["open_counts"]=={"design":5,"print":4}
    assert list(csv.reader(io.StringIO(r["csv"])))[-2]==["2024-03-02","yes","explicit_open","weekly_open"]
    positives+=1
    # A fixed independently known Monday-to-Sunday week; compare every pair of weekly masks.
    ds=["2024-01-01","2024-01-02","2024-01-03","2024-01-04","2024-01-05","2024-01-06","2024-01-07"]
    for x,y in itertools.product(range(128),repeat=2):
        wx=[i+1 for i in range(7) if x & 1<<i]
        wy=[i+1 for i in range(7) if y & 1<<i]
        z=compare({"start":ds[0],"end":ds[-1],"calendars":[cal("A",wx),cal("B",wy)]})
        assert z["shared_dates"]==[d for i,d in enumerate(ds) if (x&y)&1<<i]
        assert z["open_counts"]=={"A":x.bit_count(),"B":y.bit_count()}
        positives+=1
    for d in ["0001-01-01","9999-12-31","2000-02-29"]:
        z=compare({"start":d,"end":d,"calendars":[cal("A",[],[d]),cal("B",[],[d])]})
        assert z["shared_dates"]==[d]
        positives+=1
    invalid=[{**a,"start":"2024-02-30"},{**a,"end":"2023-01-01"},{**a,"end":"2026-01-01"},{**a,"calendars":[cal("A",[1]),cal("A",[2])]},{**a,"calendars":[cal("A",[True]),cal("B",[2])]},{**a,"calendars":[cal("A",[1,1]),cal("B",[2])]},{**a,"calendars":[cal("A",[],["2024-02-27"],["2024-02-27"]),cal("B",[2])]},{**a,"calendars":[cal("A",[],["2024-01-01"]),cal("B",[2])]},{**a,"calendars":[cal("=A",[1]),cal("B",[2])]}]
    for bad in invalid:
        try: compare(bad)
        except ValueError: refusals+=1
        else: raise AssertionError("expected invalid")
    print(json.dumps({"positive_cases":positives,"expected_refusals":refusals,"sample_shared_dates":r["shared_dates"],"scope":"Supplied fictional date calendars only; no actual host access."},sort_keys=True))
if __name__=="__main__":run()
