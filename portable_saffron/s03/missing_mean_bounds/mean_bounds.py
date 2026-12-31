"""Exact full-population mean bounds under explicit missing-value assumptions."""
import hashlib,json,re,sys
from fractions import Fraction
LIMIT=65536
NUM=re.compile(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?\Z")
def number(token):
    if not NUM.fullmatch(token): raise ValueError("numeric token exceeds decimal precision or uses exponent")
    return Fraction(token)
def constant(token):
    raise ValueError("non-finite numeric token")
def unique(pairs):
    out={}
    for key,value in pairs:
        if key in out: raise ValueError("duplicate object key")
        out[key]=value
    return out
def evaluate(raw):
    if len(raw)>LIMIT: raise ValueError("input exceeds 65536 bytes")
    data=json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_int=number,parse_float=number,parse_constant=constant)
    if type(data) is not dict or set(data)!={"columns","rows"}: raise ValueError("expected columns and rows")
    cols,rows=data["columns"],data["rows"]
    if type(cols) is not list or not 1<=len(cols)<=16: raise ValueError("expected 1–16 columns")
    if type(rows) is not list or not 1<=len(rows)<=64 or any(type(r) is not dict for r in rows):
        raise ValueError("expected 1–64 row objects")
    result=[];seen=set()
    for spec in cols:
        if type(spec) is not dict or set(spec)!={"name","lower","upper"}: raise ValueError("invalid column spec")
        name,lo,hi=(spec[k] for k in ("name","lower","upper"))
        if type(name) is not str or not 1<=len(name)<=128 or name in seen: raise ValueError("invalid or duplicate column")
        if type(lo) is not Fraction or type(hi) is not Fraction or lo>hi: raise ValueError("invalid numeric bounds")
        seen.add(name)
        counts={k:0 for k in ("absent","null","blank","zero","nonzero_numeric","boolean","text","other")}
        observed=[];outside=0
        for r in rows:
            if name not in r: k="absent"
            else:
                v=r[name]
                if v is None: k="null"
                elif type(v) is bool: k="boolean"
                elif type(v) is Fraction:
                    k="zero" if v==0 else "nonzero_numeric"
                    observed.append(v)
                    outside+=not lo<=v<=hi
                elif type(v) is str: k="blank" if not v.strip() else "text"
                else: k="other"
            counts[k]+=1
        n=len(rows);m=sum(counts[k] for k in ("absent","null","blank"));bad=sum(counts[k] for k in ("boolean","text","other"))
        total=sum(observed,Fraction())
        lower_upper=None if outside or bad else [str((total+m*lo)/n),str((total+m*hi)/n)]
        reasons=[]
        if outside: reasons.append("observed_numeric_outside_assumption")
        if bad: reasons.append("invalid_nonmissing_type")
        result.append({"name":name,"row_count":n,"counts":counts,"observed_count":len(observed),
                       "observed_mean":str(total/len(observed)) if observed else None,
                       "assumed_missing_range":[str(lo),str(hi)],"missing_count":m,
                       "invalid_count":bad,"outside_count":outside,"full_mean_bounds":lower_upper,
                       "unavailable_reasons":reasons})
    return {"schema":"saffron-missing-mean-bounds-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "assumption":"absent/null/blank numeric values lie inside the caller's per-column range; no imputation performed",
            "columns":result}
def main():
    try:out=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print(json.dumps({"error":str(exc)},ensure_ascii=True));return 2
    print(json.dumps(out,indent=2,sort_keys=True));return 0
if __name__=="__main__": raise SystemExit(main())
