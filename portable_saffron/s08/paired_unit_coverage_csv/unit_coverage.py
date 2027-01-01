"""Caller-declared mixed ordinary-unit pair coverage; exact rational receipts."""
import hashlib,json,re,sys
from pathlib import Path
from fractions import Fraction as F
PIN="ebb91daca6398d2748a7aabb7df6f28976de344d6135ebdabb12e985b03040a4"
PAIR_STATES=("incomplete","invalid","exact_only","decimal_eligible")
SIDE_STATES=("not_supplied","reported_null","missing_field","invalid","valid")
def inspect_pairs(a):
    if hashlib.sha256(Path(__file__).with_name("pair_units.py").read_bytes()).hexdigest()!=PIN:raise ValueError("unit source mismatch")
    from pair_units import TABLE,convert,compare
    if type(a) is not dict or a.keys()!={"dimension","pairs"} or type(a["dimension"]) is not str or a["dimension"] not in TABLE or type(a["pairs"]) is not list or len(a["pairs"])>500:raise ValueError("explicit dimension and bounded pairs required")
    d=a["dimension"];seen=set();rows=[]
    def side(p,k):
        if k not in p:return "not_supplied",None
        v=p[k]
        if v is None:return "reported_null",None
        if type(v) is dict and v.keys()<{"value","unit"}:return "missing_field",None
        try:return "valid",str(convert(d,v))
        except ValueError:return "invalid",None
    for x in a["pairs"]:
        if type(x) is not dict or not {"id"}<=x.keys()<={"id","before","after"}:raise ValueError("pair fields")
        k=x["id"]
        if type(k) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",k) or k in seen:raise ValueError("unique explicit ASCII ID required")
        seen.add(k);b,bv=side(x,"before");c,cv=side(x,"after")
        r=dict(id=k,before_state=b,after_state=c,before_exact=bv,after_exact=cv,before_decimal=None,after_decimal=None,delta_exact=None)
        if b==c=="valid":
            q=compare(dict(dimension=d,before=x["before"],after=x["after"]))
            r.update(before_decimal=q["before_decimal"],after_decimal=q["after_decimal"],delta_exact=q["delta_exact"],pair_state="decimal_eligible" if q["decimal_pair_eligible"] else "exact_only")
        else:r["pair_state"]="invalid" if "invalid" in (b,c) else "incomplete"
        rows.append(r)
    rows.sort(key=lambda r:r["id"])
    n=len(rows);deltas=[F(x["delta_exact"]) for x in rows if x["delta_exact"] is not None];e=sum(x["pair_state"]=="decimal_eligible" for x in rows)
    summary=dict(pairs=n,comparable=len(deltas),decimal_eligible=e,comparable_fraction=str(F(len(deltas),n)) if n else None,decimal_eligible_fraction=str(F(e,n)) if n else None,delta_sum_exact=str(sum(deltas)) if deltas else None,mean_delta_exact=str(sum(deltas)/len(deltas)) if deltas else None,pair_states={k:sum(r["pair_state"]==k for r in rows) for k in PAIR_STATES},**{k+"_states":{s:sum(r[k+"_state"]==s for r in rows) for s in SIDE_STATES} for k in ("before","after")})
    return dict(schema="paired-unit-coverage-v1",dimension=d,base_unit=TABLE[d][0],delta_unit="dK" if d=="temperature_absolute" else TABLE[d][0],source_sha256=PIN,summary=summary,rows=rows,scope="Exact comparable delta summary only; no replacement of missing values, no rounding or automatic import.")
if __name__=="__main__":print(json.dumps(inspect_pairs(json.load(sys.stdin)),ensure_ascii=False,sort_keys=True,indent=2))
