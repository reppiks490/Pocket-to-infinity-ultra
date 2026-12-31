import csv,datetime as dt,io,random,json
from business_day_plan import plan
base={"start":"2026-12-31","end":"2027-02-15","workweek":[1,2,3,4,5],"holidays":["2027-01-01"]}
rows=[{"id":"A","days":2,"predecessors":[]},{"id":"B","days":3,"predecessors":["A"]},{"id":"C","days":1,"predecessors":["A"]},{"id":"D","days":1,"predecessors":["B","C"]}]
out=plan(dict(base,tasks=rows));m={r["id"]:r for r in out["tasks"]}
assert out["project_last_workday"]=="2027-01-08" and out["project_workdays"]==6
assert m["A"]["earliest_last_workday"]=="2027-01-04" and m["C"]["slack_workdays"]==2
assert len(list(csv.DictReader(io.StringIO(out["csv"]))))==4
pos=1;neg=0;rng=random.Random(92)
# Independent enumeration of all paths in a small acyclic task graph.
for _ in range(120):
    n=5;dur=[rng.randint(1,3) for i in range(n)]
    edges=[[(j) for j in range(i) if rng.random()<0.4] for i in range(n)]
    tasks=[{"id":f"T{i}","days":dur[i],"predecessors":[f"T{j}" for j in edges[i]]} for i in range(n)]
    def paths(i):return [[i]]+[p+[i] for j in edges[i] for p in paths(j)]
    allpaths=[p for i in range(n) for p in paths(i)]
    lengths=[sum(dur[j] for j in p) for p in allpaths];finish=max(lengths)
    r=plan(dict(base,tasks=list(reversed(tasks))))
    assert r["project_workdays"]==finish
    for i,row in enumerate(r["tasks"]):
        end=max(sum(dur[j] for j in p) for p in paths(i))
        through=max(length for p,length in zip(allpaths,lengths) if i in p)
        assert row["slack_workdays"]==finish-through
        # Independently mark each ordinal workday from the explicit calendar.
        day=dt.date(2026,12,31);k=0
        while True:
            if day.weekday()<5 and day.isoformat()!="2027-01-01":
                k+=1
                if k==end:break
            day+=dt.timedelta(days=1)
        assert row["earliest_last_workday"]==day.isoformat()
    pos+=1
for bad in [dict(base,tasks=[]),dict(base,tasks=rows,workweek=[True]),dict(base,tasks=rows,workweek=[1,1]),dict(base,tasks=rows,end=base["start"]),dict(base,tasks=[{"id":"A","days":1,"predecessors":["A"]}]),dict(base,tasks=[{"id":"A","days":1,"predecessors":["Z"]}]),dict(base,tasks=[{"id":"=FORMULA","days":1,"predecessors":[]}]),dict(base,tasks=[{"id":"A","days":0,"predecessors":[]}]),dict(base,tasks=rows,holidays=["2027-01-01","2027-01-01"])]:
    try:plan(bad)
    except ValueError:neg+=1
    else:raise AssertionError("invalid plan accepted")
print(json.dumps({"positive":pos,"refusals":neg,"fixture":{"last_workday":out["project_last_workday"],"slack_C":m["C"]["slack_workdays"],"csv_rows":4}}))
