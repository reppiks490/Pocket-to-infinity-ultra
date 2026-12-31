"""Quality denominators across supplied literal record pairs, no matching or imputation."""
import hashlib,json,re,sys
from pathlib import Path
from fractions import Fraction
PIN="08e4c424b204e9cc8ed5d2dec7b703b62d16b35f763e0db35bb1158ad49b4828"
LIMIT=262144
CATS=("absent","null","blank","zero","boolean","integer","text")
STATUS=("agreed","conflict","left_only","right_only","both_absent")
def fail():raise ValueError("invalid paired quality worksheet")
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail()
        d[k]=v
    return d
def classify(r,k):
    if k not in r:return "absent"
    v=r[k]
    if v is None:return "null"
    if type(v)is bool:return "boolean"
    if type(v)is int:return "zero" if v==0 else "integer"
    return "blank" if v=="" else "text"
def evaluate(raw):
    if not 0<len(raw)<=LIMIT:fail()
    dep=Path(__file__).resolve().with_name("literal_record_reconcile.py")
    if hashlib.sha256(dep.read_bytes()).hexdigest()!=PIN:fail()
    from literal_record_reconcile import reconcile
    a=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:fail())
    if type(a)is not dict or set(a)!={"pairs"} or type(a["pairs"])is not list or not 1<=len(a["pairs"])<=64:fail()
    pairs=a["pairs"];seen=set();fields=set();receipts=[]
    for p in pairs:
        if type(p)is not dict or set(p)!={"id","left","right"} or type(p["id"])is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}",p["id"]) or p["id"] in seen:fail()
        seen.add(p["id"]);r=reconcile({"left":p["left"],"right":p["right"]})
        fields.update(p["left"]);fields.update(p["right"])
        if len(fields)>256:fail()
        receipts.append({"id":p["id"],"receipt":r})
    out=[]
    for k in sorted(fields):
        lc=dict.fromkeys(CATS,0);rc=dict.fromkeys(CATS,0);statuses=dict.fromkeys(STATUS,0);both_observed=0
        for p in pairs:
            l,r=p["left"],p["right"];lt,rt=classify(l,k),classify(r,k);lc[lt]+=1;rc[rt]+=1
            if lt=="absent":s="both_absent" if rt=="absent" else "right_only"
            elif rt=="absent":s="left_only"
            else:s="agreed" if type(l[k])is type(r[k]) and l[k]==r[k] else "conflict"
            statuses[s]+=1
            if lt not in ("absent","null","blank") and rt not in ("absent","null","blank"):both_observed+=1
        both=statuses["agreed"]+statuses["conflict"]
        assert sum(lc.values())==sum(rc.values())==sum(statuses.values())==len(pairs)
        out.append({"field":k,"left":lc,"right":rc,"statuses":statuses,"both_present":both,"both_nonblank_nonnull":both_observed,"agreement_fraction":str(Fraction(statuses["agreed"],both)) if both else None})
    return {"pair_count":len(pairs),"field_count":len(fields),"input_sha256":hashlib.sha256(raw).hexdigest(),"fields":out,"pair_receipts":receipts,"scope":"Pairs explicitly supplied, no inferred identity or imputation. Present includes explicit null/empty; observed excludes absent, null and exactly empty string. Whitespace-only is literal text. Agreement denominator is both present; null if none."}
def main():
    try:
        out=json.dumps(evaluate(sys.stdin.buffer.read(LIMIT+1)),ensure_ascii=True,sort_keys=True,separators=(",",":"))
        if len(out)>8388608:fail()
        print(out)
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError):print("Invalid paired quality worksheet",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
