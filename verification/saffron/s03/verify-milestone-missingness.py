"""Independent manual null versus zero date variance controls."""
import copy,hashlib,json,platform
from pathlib import Path
from milestone_variance import compare
def row(id,baseline,revised):return dict(id=id,baseline=baseline,revised=revised)
rows=[row("same","2028-02-29","2028-02-29"),row("later","2028-02-28","2028-03-01"),row("earlier","2027-01-01","2026-12-31"),row("new",None,"2028-02-29"),row("removed","2028-02-29",None)]
statuses=[("unchanged",0),("later",2),("earlier",-1),("unplanned",None),("unscheduled",None)]
cases=[]
def positive(id,rows,sts):
    expected=dict(milestones=[dict(**r,status=st,calendar_day_variance=v) for r,(st,v) in zip(rows,sts)],counts={k:sum(x[0]==k for x in sts) for k in ("later","earlier","unchanged","unplanned","unscheduled")},unit="calendar days",comparable=sum(x[1] is not None for x in sts))
    q=dict(milestones=rows);actual=compare(q);assert actual==expected,(id,actual,expected)
    cases.append(dict(id=id,input=q,expected=expected,actual=actual,status="PASS"))
positive("five-disjoint-states",rows,statuses)
positive("permuted-row-order",list(reversed(rows)),list(reversed(statuses)))
positive("only-incomparable",rows[3:],statuses[3:])
assert sum(x[1] or 0 for x in statuses)/len(statuses)==.2
assert sum(x[1] for x in statuses if x[1] is not None)/3==1/3
def refuse(id,r):
    q=dict(milestones=r)
    try:compare(q)
    except ValueError:cases.append(dict(id=id,input=q,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
refuse("both-null",[row("missing",None,None)])
refuse("blank-is-not-null",[row("blank","","2028-02-29")])
refuse("numeric-zero-is-not-date",[row("zero",0,"2028-02-29")])
refuse("missing-field",[dict(id="absent",revised="2028-02-29")])
refuse("malformed-date",[row("bad","2027-02-29","2027-03-01")])
print(json.dumps(dict(source_pin="cc78729e3a1dcd5bb3c5c6e78f1748e18c25dcb6",source_sha256=hashlib.sha256(Path("milestone_variance.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,counterfactual="Treating both unavailable variances as numeric zero creates artificial mean 1/5 instead of comparable mean 1/3.",limits="Synthetic fictional project dates; source reports counts and day variance, not a mean or operational project outcome."),sort_keys=True,indent=2))
