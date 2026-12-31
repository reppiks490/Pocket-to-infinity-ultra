"""Canonical inert typed roadmap observation summary; no formula evaluation."""
import csv,hashlib,io,json,sys
from pathlib import Path
from roadmap_observation import observe,STATES
PIN="bdaca2cf7c902d1601dafd4c8abea093085a4745c38ddd54c399de84bd315979"
HEADER=("kind","key","value","id","title","owner","owner_key","planned_start","planned_finish","planned_days","model_wait_days","state","reported_days","variance_days")
def enc(v):
    if v is None:return "n:"
    if type(v) is int:return "i:"+str(v)
    if type(v) is str:return "s:"+v
    raise ValueError("unsupported value")
def flat(s):
    return {**{k:v for k,v in s.items() if k!="states"},**{"state."+k:s["states"][k] for k in STATES}}
def export_csv(a):
    if hashlib.sha256(Path(__file__).with_name("roadmap_observation.py").read_bytes()).hexdigest()!=PIN:raise ValueError("observation source mismatch")
    r=observe(a);digest=hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(HEADER)
    def row(**kw):w.writerow([enc(kw.get(k)) for k in HEADER])
    meta={k:r[k] for k in ("schema","source_sha256","modeled_plan_sha256","modeled_workdays","modeled_lower_bound_days")}
    meta.update(flat(r["summary"]));meta["canonical_observation_sha256"]=digest
    for k,v in meta.items():row(kind="meta",key=k,value=v)
    for g in r["owner_groups"]:
        for k,v in flat(g["summary"]).items():row(kind="group",owner_key=g["owner_key"],key=k,value=v)
    for x in r["tasks"]:row(kind="task",**x)
    return s.getvalue()
def verify_csv(a,s):
    if type(s) is not str or len(s)>1_000_000 or export_csv(a)!=s:raise ValueError("altered or noncanonical diagnostic CSV")
    return True
if __name__=="__main__":sys.stdout.buffer.write(export_csv(json.load(sys.stdin)).encode("utf-8"))
