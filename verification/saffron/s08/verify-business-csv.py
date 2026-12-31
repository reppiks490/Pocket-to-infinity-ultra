"""S08 exact editable CSV interchange on reviewed business-day plan."""
import csv,hashlib,io,json,platform
from pathlib import Path
from business_day_plan import plan
PIN="985b44ab54d5df85b2e2cb5daa979f5ab4a6652f"
base={"start":"2024-02-28","end":"2024-03-05","workweek":[1,2,3,4,5],"holidays":["2024-03-01"]}
rows=[{"id":"Z","days":1,"predecessors":[]},{"id":"Join","days":2,"predecessors":["Z","A"]},{"id":"Q","days":1,"predecessors":[]},{"id":"A","days":1,"predecessors":[]}]
header="task_id,workdays,predecessors,earliest_start,earliest_last_workday,latest_start,latest_last_workday,slack_workdays\n"
gold=header+"A,1,,2024-02-28,2024-02-28,2024-02-28,2024-02-28,0\nJoin,2,A;Z,2024-02-29,2024-03-04,2024-02-29,2024-03-04,0\nQ,1,,2024-02-28,2024-02-28,2024-03-04,2024-03-04,2\nZ,1,,2024-02-28,2024-02-28,2024-02-28,2024-02-28,0\n"
cases=[]
def check(name,req,expected):
    try:actual=plan(req)["csv"]
    except ValueError as e:actual=str(e)
    assert actual==expected,(name,actual,expected)
    positive=expected.startswith(header)
    if positive:
        table=list(csv.reader(io.StringIO(actual,newline="")))
        assert all(len(r)==8 for r in table)
        b=io.StringIO(newline="");csv.writer(b,lineterminator="\n").writerows(table)
        assert b.getvalue()==actual
    cases.append(dict(id=name,input=req,expected=expected,actual=actual,status="pass" if positive else "refused_as_expected"))
check("exact-csv",dict(base,tasks=rows),gold)
check("reverse-row-dependency-order",dict(base,tasks=[{**r,"predecessors":r["predecessors"][::-1]} for r in rows[::-1]]),gold)
label="A"+"b"*47
check("max-literal-id",dict(base,tasks=[{"id":label,"days":1,"predecessors":[]}]),header+label+",1,,2024-02-28,2024-02-28,2024-02-28,2024-02-28,0\n")
for name,label in [("comma-id","A,B"),("semicolon-id","A;B"),("newline-id","A\nB"),("overlength-id","A"+"b"*48)]:
    check(name,dict(base,tasks=[{"id":label,"days":1,"predecessors":[]}]),"invalid or duplicate task ID")
# Preserve the empty predecessor field, not a missing column.
wrong=gold.replace("A,1,,","A,1,",1)
assert len(list(csv.reader(io.StringIO(wrong)))[1])==7
assert wrong!=gold
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/p06/business_day_plan/business_day_plan.py",source_sha256=hashlib.sha256(Path("business_day_plan.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control=dict(wrong_row_width=7,expected_row_width=8,detected=True),limitations="Restricted ASCII task IDs, exact UTF-8/LF CSV for supplied calendar only. No active content, spreadsheet application, calendar writes, resource guarantees or deployed host."),sort_keys=True,indent=2))
