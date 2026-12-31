"""Exact weighted-mean leave-one-out influence and concentration report."""
from fractions import Fraction
import hashlib,json,re,sys
LIMIT=65536
NUM=re.compile(r"[+-]?[0-9]{1,18}(?:\.[0-9]{1,12})?\Z")
def parse(x):
    if type(x) is not str or not NUM.fullmatch(x): raise ValueError("expected bounded decimal string")
    return Fraction(x)
def unique(items):
    d={}
    for k,v in items:
        if k in d: raise ValueError("duplicate JSON field")
        d[k]=v
    return d
def evaluate(raw):
    if len(raw)>LIMIT: raise ValueError("input exceeds 65536 bytes")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"observations"}: raise ValueError("expected observations envelope")
    rows=a["observations"]
    if type(rows) is not list or not 1<=len(rows)<=64: raise ValueError("expected 1–64 observations")
    seen=set();obs=[]
    for r in rows:
        if type(r) is not dict or set(r)!={"id","value","weight"}: raise ValueError("invalid row")
        name=r["id"]
        if type(name) is not str or not 1<=len(name)<=128 or name in seen: raise ValueError("duplicate or invalid ID")
        value,w=parse(r["value"]),parse(r["weight"])
        if w<0: raise ValueError("negative weight")
        seen.add(name);obs.append((name,value,w))
    total=sum((w for _,_,w in obs),Fraction())
    if total==0: raise ValueError("all weights zero")
    numerator=sum((v*w for _,v,w in obs),Fraction());mean=numerator/total
    concentration=sum(((w/total)**2 for _,_,w in obs),Fraction())
    rows=[];influence=[]
    for name,value,w in obs:
        remaining=total-w
        loo=(numerator-value*w)/remaining if remaining else None
        delta=loo-mean if loo is not None else None
        if w and delta is not None: influence.append((name,abs(delta)))
        rows.append({"id":name,"weight_share":str(w/total),
                     "leave_one_out_mean":str(loo) if loo is not None else None,
                     "delta":str(delta) if delta is not None else None})
    peak=max((x[1] for x in influence),default=None)
    return {"schema":"saffron-weighted-influence-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "weighted_mean":str(mean),"total_weight":str(total),"weight_concentration":str(concentration),
            "effective_sample_size":str(1/concentration),"observations":rows,
            "most_influential_ids":[n for n,d in influence if d==peak]}
def main():
    try:r=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as exc:
        print(json.dumps({"error":str(exc)}));return 2
    print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
