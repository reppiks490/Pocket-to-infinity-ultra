"""Canonical typed paired-unit coverage CSV, exact fractions without conversion."""
import csv,hashlib,io,json,sys
from pathlib import Path
from unit_coverage import inspect_pairs,PAIR_STATES,SIDE_STATES
PIN="dd9a14e7188488ed21c6034a0943d8782f8ec028bdc2ff384474daeddc8dfe93"
HEADER=("kind","key","value","id","before_state","after_state","before_exact","after_exact","before_decimal","after_decimal","delta_exact","pair_state")
def enc(v):
    if v is None:return "n:"
    if type(v) is int:return "i:"+str(v)
    if type(v) is str:return "s:"+v
    raise ValueError("unsupported field")
def export_csv(a):
    if hashlib.sha256(Path(__file__).with_name("unit_coverage.py").read_bytes()).hexdigest()!=PIN:raise ValueError("coverage source mismatch")
    r=inspect_pairs(a);q=r["summary"];digest=hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(HEADER)
    def row(**kw):w.writerow([enc(kw.get(k)) for k in HEADER])
    meta={k:r[k] for k in ("schema","dimension","base_unit","delta_unit","source_sha256")}
    meta.update({k:q[k] for k in ("pairs","comparable","decimal_eligible","comparable_fraction","decimal_eligible_fraction","delta_sum_exact","mean_delta_exact")})
    meta.update({"pair."+k:q["pair_states"][k] for k in PAIR_STATES})
    for side in ("before","after"):meta.update({side+"."+k:q[side+"_states"][k] for k in SIDE_STATES})
    meta["canonical_coverage_sha256"]=digest
    for k,v in meta.items():row(kind="meta",key=k,value=v)
    for x in r["rows"]:row(kind="pair",**x)
    return s.getvalue()
def verify_csv(a,s):
    if type(s) is not str or len(s)>1_000_000 or export_csv(a)!=s:raise ValueError("altered or noncanonical CSV")
    return True
if __name__=="__main__":sys.stdout.buffer.write(export_csv(json.load(sys.stdin)).encode("utf-8"))
