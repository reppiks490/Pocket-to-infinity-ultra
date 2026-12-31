"""S09 exact schema evolution for reviewed precedence-plan source."""
from copy import deepcopy
import hashlib,json,platform
from pathlib import Path
from business_day_plan import plan
PIN="985b44ab54d5df85b2e2cb5daa979f5ab4a6652f"
base={"start":"2024-02-28","end":"2024-03-05","workweek":[1,2,3,4,5],"holidays":["2024-03-01"],"tasks":[{"id":"A","days":1,"predecessors":[]},{"id":"B","days":1,"predecessors":["A"]}]}
def project(r):
    return {"project_workdays":r["project_workdays"],"last":r["project_last_workday"],"rows":[[x["id"],x["workdays"],x["predecessors"],x["earliest_start"],x["slack_workdays"]] for x in r["tasks"]]}
gold={"project_workdays":2,"last":"2024-02-29","rows":[["A",1,[],"2024-02-28",0],["B",1,["A"],"2024-02-29",0]]}
cases=[]
def check(name,req,exp):
    try:actual=project(plan(req))
    except ValueError as e:actual=str(e)
    assert actual==exp,(name,actual,exp)
    cases.append(dict(id=name,input=req,expected=exp,actual=actual,status="refused_as_expected" if isinstance(exp,str) else "pass"))
check("typed-schema-baseline",base,gold)
check("reordered-object-keys",{k:base[k] for k in reversed(base)},gold)
for name,section,key,value,remove,err in [
("extra-root-field",None,"notes","",False,"invalid plan"),
("missing-holidays",None,"holidays",None,True,"invalid plan"),
("extra-task-field",0,"notes","",False,"invalid task"),
("missing-predecessors",0,"predecessors",None,True,"invalid task"),
("nullable-duration",0,"days",None,False,"invalid duration"),
("boolean-duration",0,"days",True,False,"invalid duration"),
("string-duration",0,"days","1",False,"invalid duration"),
("duplicate-predecessor",1,"predecessors",["A","A"],False,"invalid predecessor list"),
("nullable-predecessors",0,"predecessors",None,False,"invalid predecessor list"),
]:
    req=deepcopy(base);target=req if section is None else req["tasks"][section]
    if remove:del target[key]
    else:target[key]=value
    check(name,req,err)
# Conflating bool and int would silently accept a wrong declared duration.
assert cases[0]["actual"]["rows"][0][1]==1 and next(c for c in cases if c["id"]=="boolean-duration")["actual"]=="invalid duration"
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/p06/business_day_plan/business_day_plan.py",source_sha256=hashlib.sha256(Path("business_day_plan.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control=dict(wrong_bool_coercion=1,observed="invalid duration",detected=True),limitations="Exact supplied Python object schema, no JSON transport lexical or duplicate-object-key claim; no actual scheduling, calendar writes, resource guarantees or native deployment."),sort_keys=True,indent=2))
