"""Exact typed CSV summary for explicitly supplied paired-run admission diagnostics."""
import csv,hashlib,io,json,sys
from pathlib import Path
from study_admission import inspect_runs,STATES
PIN="dd6d868df9968be2e4c0155089565efda4ffca70cd400d244f597cc567c37f6b"
HEADER=("kind","key","value","id","before_state","before_sha256","before_codepoints","after_state","after_sha256","after_codepoints","eligible")
def enc(v):
    if v is None:return "n:"
    if type(v) is bool:return "b:"+str(v).lower()
    if type(v) is int:return "i:"+str(v)
    if type(v) is str:return "s:"+v
    raise ValueError("unsupported value")
def export_csv(a):
    if hashlib.sha256(Path(__file__).with_name("study_admission.py").read_bytes()).hexdigest()!=PIN:raise ValueError("admission source mismatch")
    r=inspect_runs(a);q=r["summary"]
    digest=hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(HEADER)
    def row(**kw):w.writerow([enc(kw.get(k)) for k in HEADER])
    meta={"schema":r["schema"],"union_ids":q["union_ids"],"eligible_pairs":q["eligible_pairs"],"eligible_fraction":q["eligible_fraction"],"all_ready":q["all_ready"]}
    for side in ("before","after"):
        for state in STATES:meta[side+"."+state]=q[side][state]
    meta["canonical_admission_sha256"]=digest
    for k,v in meta.items():row(kind="meta",key=k,value=v)
    for x in r["rows"]:
        d={"kind":"record","id":x["id"],"eligible":x["eligible"]}
        for side in ("before","after"):
            d.update({side+"_state":x[side]["state"],side+"_sha256":x[side]["value_sha256"],side+"_codepoints":x[side]["codepoints"]})
        row(**d)
    return s.getvalue()
def verify_csv(a,s):
    if type(s) is not str or len(s)>1_000_000 or export_csv(a)!=s:raise ValueError("altered/noncanonical diagnostic CSV")
    return True
if __name__=="__main__":sys.stdout.buffer.write(export_csv(json.load(sys.stdin)).encode("utf-8"))
