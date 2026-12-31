"""Exact descriptive weighted tail trimming and winsorization for ordinary data."""
from collections import defaultdict
from fractions import Fraction
import hashlib,json,re,sys
LIMIT=65536
TOKEN=re.compile(r"[+-]?[0-9]{1,12}(?:/[0-9]{1,12}|\.[0-9]{1,12})?\Z")
def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate JSON field")
        result[k]=v
    return result
def number(v):
    if type(v) is not str or not TOKEN.fullmatch(v):raise ValueError("expected bounded decimal or rational string")
    try:return Fraction(v)
    except ZeroDivisionError:raise ValueError("zero denominator") from None
def evaluate(raw):
    if type(raw) is not bytes or len(raw)>LIMIT:raise ValueError("invalid input or over 65536 bytes")
    d=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(d) is not dict or set(d)!={"trim_each_tail","observations"}:raise ValueError("unexpected input fields")
    trim=number(d["trim_each_tail"])
    if not 0<=trim<Fraction(1,2):raise ValueError("trim each tail must be in [0, 1/2)")
    rows=d["observations"]
    if type(rows) is not list or not 1<=len(rows)<=64:raise ValueError("expected 1–64 observations")
    bins=defaultdict(Fraction)
    zeros=0
    for row in rows:
        if type(row) is not dict or set(row)!={"value","weight"}:raise ValueError("invalid observation")
        value,weight=number(row["value"]),number(row["weight"])
        if weight<0:raise ValueError("negative weight")
        if weight:bins[value]+=weight
        else:zeros+=1
    if not bins:raise ValueError("no positive weight")
    total=sum(bins.values());cut=total*trim;end=total-cut
    retained=total-2*cut;cursor=Fraction(0);median=None
    kept=[];detail=[]
    for value,weight in sorted(bins.items()):
        nxt=cursor+weight
        active=max(Fraction(0),min(nxt,end)-max(cursor,cut))
        if median is None and nxt>=total/2:median=value
        if active:kept.append((value,active))
        detail.append({"value":str(value),"weight":str(weight),"retained_weight":str(active)})
        cursor=nxt
    if sum(w for _,w in kept)!=retained:raise ValueError("retained weight mismatch")
    lo,hi=kept[0][0],kept[-1][0]
    mean=sum(v*w for v,w in bins.items())/total
    trimmed=sum(v*w for v,w in kept)/retained
    wins=sum(max(lo,min(hi,v))*w for v,w in bins.items())/total
    return {"schema":"saffron-weighted-trim-v1","input_sha256":hashlib.sha256(raw).hexdigest(),"observations":len(rows),"zero_weight_rows":zeros,"distinct_positive_values":len(bins),"total_weight":str(total),"trim_each_tail":str(trim),"trimmed_weight_each_tail":str(cut),"retained_weight":str(retained),"mean":str(mean),"median":str(median),"trimmed_mean":str(trimmed),"winsorized_mean":str(wins),"retained_min":str(lo),"retained_max":str(hi),"bins":detail,"convention":"frequency mass: remove exact mass from each tail, including partial bins; winsorized mean clamps all original values to first/last strictly retained bin; median is lower inverse CDF. Descriptive only, not a sampling confidence interval."}
def main():
    try:r=evaluate(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as e:
        print("Invalid input:",e,file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
