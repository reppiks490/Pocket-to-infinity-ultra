import csv,io,json,hashlib,copy,unicodedata
from fractions import Fraction
from roadmap_csv import export_csv,verify_csv
from roadmap_observation import observe
from pathlib import Path
HEADER="kind,key,value,id,title,owner,owner_key,planned_start,planned_finish,planned_days,model_wait_days,state,reported_days,variance_days".split(",")
states=("not_supplied","missing_value","reported_null","invalid","recorded_zero","recorded_positive")
def typed(s):
    if s=="n:":return None
    if s.startswith("i:"):return int(s[2:])
    if s.startswith("s:"):return s[2:]
    raise AssertionError(s)
def totals(rows):
    matching=[x for x in rows if x["reported_days"] is not None]
    ms=sum(x["planned_days"] for x in matching)
    actual=sum(x["reported_days"] for x in matching) if matching else None
    return dict(tasks=len(rows),observed_tasks=len(matching),coverage_fraction=str(Fraction(len(matching),len(rows))),planned_days_all=sum(x["planned_days"] for x in rows),planned_days_matched=ms,reported_days=actual,variance_days=None if actual is None else actual-ms,**{"state."+s:sum(x["state"]==s for x in rows) for s in states})
fields=0;max_rows=0
for n in range(1,41):
    tasks=[dict(id=f"T{i:02}",title='=title, "é" 🐸' if i%3==0 else "Ｔask "+str(i),owner=["Team A","ＴＥＡＭ  A","équipe","Straße"][i%4],days=i%30+1,depends=[]) for i in range(n)]
    observations=[dict(id=t["id"],**([{}, {}, {"reported_days":None},{"reported_days":True},{"reported_days":0},{"reported_days":12}][i%6])) for i,t in enumerate(tasks) if i%6!=0]
    a=dict(plan=dict(start="2026-12-28",holidays=["2027-01-01"],tasks=tasks),observations=observations)
    actual=export_csv(a);r=observe(a)
    reader=csv.reader(io.StringIO(actual,newline=""),strict=True);assert next(reader)==HEADER
    values=[dict(zip(HEADER,map(typed,row))) for row in reader]
    assert all(len(x)==14 for x in values)
    expected_meta={k:r[k] for k in ("schema","source_sha256","modeled_plan_sha256","modeled_workdays","modeled_lower_bound_days")}
    expected_meta.update(totals(r["tasks"]));expected_meta["canonical_observation_sha256"]=hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    expected=[]
    def row(**d):return {k:d.get(k) for k in HEADER}
    for k,v in expected_meta.items():expected.append(row(kind="meta",key=k,value=v))
    for owner in sorted({x["owner_key"] for x in r["tasks"]}):
        group=[x for x in r["tasks"] if x["owner_key"]==owner]
        for k,v in totals(group).items():expected.append(row(kind="group",owner_key=owner,key=k,value=v))
    for x in r["tasks"]:expected.append(row(kind="task",**x))
    assert values==expected
    assert actual.count("\r\n")==len(values)+1
    assert all(cell.startswith(("s:","i:","n:")) for row in list(csv.reader(io.StringIO(actual,newline="")))[1:] for cell in row)
    rev=dict(plan=dict(a["plan"],tasks=list(reversed(tasks))),observations=list(reversed(observations)))
    assert export_csv(rev)==actual and verify_csv(a,actual)
    fields+=len(values)*14
    max_rows=max(max_rows,len(values))
a=json.loads(Path("example.json").read_bytes());s=export_csv(a)
refusals=0
for b in [s+" ",s.replace("\r\n","\n"),s.replace("i:0","i:1",1),None,"x"*1000001]:
    try:verify_csv(a,b)
    except ValueError:refusals+=1
    else:raise AssertionError("not refused")
for v in [dict(a,observations=[{"id":"UNKNOWN"}]),dict(a,observations=[{"id":"A"},{"id":"A"}])]:
    try:export_csv(v)
    except ValueError:refusals+=1
    else:raise AssertionError("not refused")
print(json.dumps(dict(cases=40,fields=fields,max_rows=max_rows,refusals=refusals,source_tests=3,exact_example=True)))
