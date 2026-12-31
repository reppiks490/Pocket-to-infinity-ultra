"""Caller-reported project effort coverage against a pinned date-only model."""
import hashlib,json,sys,unicodedata
from pathlib import Path
from fractions import Fraction
PIN="52892678a7896403e8239cd9942dd83c19b0cabf93a78ba0c787201d5836d9d4"
STATES=("not_supplied","missing_value","reported_null","invalid","recorded_zero","recorded_positive")
def owner_key(s):return " ".join(unicodedata.normalize("NFKC",s).casefold().split())
def digest(a):return hashlib.sha256(json.dumps(a,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
def summarize(rows):
    observed=[r for r in rows if r["reported_days"] is not None]
    matched=sum(r["planned_days"] for r in observed)
    actual=sum(r["reported_days"] for r in observed) if observed else None
    return {"tasks":len(rows),"observed_tasks":len(observed),"coverage_fraction":str(Fraction(len(observed),len(rows))) if rows else None,"planned_days_all":sum(r["planned_days"] for r in rows),"planned_days_matched":matched,"reported_days":actual,"variance_days":actual-matched if actual is not None else None,"states":{s:sum(r["state"]==s for r in rows) for s in STATES}}
def observe(a):
    if hashlib.sha256(Path(__file__).with_name("roadmap.py").read_bytes()).hexdigest()!=PIN:raise ValueError("roadmap source mismatch")
    from roadmap import schedule
    if type(a) is not dict or a.keys()!={"plan","observations"}:raise ValueError("plan and observations required")
    p=schedule(a["plan"]);ids={x["id"] for x in p["tasks"]}
    o=a["observations"]
    if type(o) is not list or len(o)>40:raise ValueError("up to 40 observations")
    seen={}
    for x in o:
        if type(x) is not dict or not {"id"}<=x.keys()<={"id","reported_days"}:raise ValueError("observation fields")
        k=x["id"]
        if type(k) is not str or k not in ids or k in seen:raise ValueError("explicit unique planned task ID")
        seen[k]=x
    rows=[]
    for x in sorted(p["tasks"],key=lambda x:x["id"]):
        k=x["id"];v=None
        if k not in seen:s="not_supplied"
        elif "reported_days" not in seen[k]:s="missing_value"
        elif seen[k]["reported_days"] is None:s="reported_null"
        elif type(seen[k]["reported_days"]) is not int or not 0<=seen[k]["reported_days"]<=365:s="invalid"
        else:v=seen[k]["reported_days"];s="recorded_zero" if v==0 else "recorded_positive"
        rows.append(dict(id=k,title=x["title"],owner=x["owner"],owner_key=owner_key(x["owner"]),planned_start=x["start"],planned_finish=x["finish"],planned_days=x["days"],model_wait_days=x["wait_days"],state=s,reported_days=v,variance_days=v-x["days"] if v is not None else None))
    groups=[{"owner_key":k,"summary":summarize([x for x in rows if x["owner_key"]==k])} for k in sorted({x["owner_key"] for x in rows})]
    return {"schema":"roadmap-observation-v1","source_sha256":PIN,"modeled_plan_sha256":digest({**p,"tasks":[{**x,"depends":sorted(x["depends"])} for x in p["tasks"]]}),"modeled_workdays":p["workdays"],"modeled_lower_bound_days":p["lower_bound_days"],"summary":summarize(rows),"tasks":rows,"owner_groups":groups,"scope":"Caller-reported effort days only; not observed elapsed time, completion, forecast or optimized schedule. Owner keys follow planning label convention, not identity inference."}
if __name__=="__main__":print(json.dumps(observe(json.load(sys.stdin)),ensure_ascii=False,sort_keys=True,indent=2))
