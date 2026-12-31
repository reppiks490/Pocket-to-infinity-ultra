"""Diagnostic preflight for caller-declared paired measurement IDs, not an importer."""
import hashlib,json,math,re,sys
from decimal import Decimal,InvalidOperation
from fractions import Fraction
STATES=("not_supplied","missing_value","reported_null","empty","whitespace","wrong_type","too_long","malformed","precision_loss","out_of_range","valid")
DECIMAL=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")
def side(rows):
    if type(rows) is not list or len(rows)>500:raise ValueError("each side requires at most 500 records")
    out={}
    for row in rows:
        if type(row) is not dict or not {"id"}<=row.keys()<={"id","value"}:raise ValueError("record fields")
        key=row["id"]
        if type(key) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",key) or key in out:raise ValueError("unique explicit ASCII record ID required")
        out[key]=row
    return out
def classify(row):
    result={"state":"not_supplied","value_sha256":None,"codepoints":None}
    if row is None:return result
    if "value" not in row:result["state"]="missing_value";return result
    v=row["value"]
    if v is None:result["state"]="reported_null";return result
    if type(v) is not str:result["state"]="wrong_type";return result
    if len(v)>4096:raise ValueError("value too long for diagnostic input")
    try:b=v.encode("utf-8")
    except UnicodeEncodeError:raise ValueError("invalid Unicode value") from None
    result.update(value_sha256=hashlib.sha256(b).hexdigest(),codepoints=len(v))
    if not v:state="empty"
    elif not v.strip():state="whitespace"
    elif len(v)>48:state="too_long"
    elif DECIMAL.fullmatch(v) is None:state="malformed"
    else:
        try:
            d=Decimal(v);f=float(v)
            if not math.isfinite(f) or not -10**9<=d<=10**9:state="out_of_range"
            elif d!=Decimal(str(f)):state="precision_loss"
            else:state="valid"
        except (InvalidOperation,OverflowError,ValueError):state="malformed"
    result["state"]=state
    return result
def inspect_runs(a):
    if type(a) is not dict or a.keys()!={"before","after"}:raise ValueError("before and after required")
    sides={k:side(a[k]) for k in ("before","after")}
    keys=sorted(sides["before"].keys()|sides["after"].keys())
    counts={k:{state:0 for state in STATES} for k in sides}
    rows=[]
    for key in keys:
        r={"id":key}
        for k in sides:
            r[k]=classify(sides[k].get(key));counts[k][r[k]["state"]]+=1
        r["eligible"]=all(r[k]["state"]=="valid" for k in sides)
        rows.append(r)
    n=sum(r["eligible"] for r in rows)
    summary={**counts,"union_ids":len(keys),"eligible_pairs":n,"eligible_fraction":str(Fraction(n,len(keys))) if keys else None,"all_ready":2<=len(keys)<=500 and len(keys)==n}
    return {"schema":"study-admission-v1","summary":summary,"rows":rows,"scope":"Diagnostic only; exact caller IDs, no imputation or automatic import. Decimal display roundtrip, not exact binary representation."}
if __name__=="__main__":print(json.dumps(inspect_runs(json.load(sys.stdin)),ensure_ascii=False,sort_keys=True,indent=2))
