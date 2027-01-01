"""Exact conserved decimal display of supplied abstract categorical lengths."""
import json,re,sys
from fractions import Fraction as F
NUM=re.compile(r'[+]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}\Z')
def parse(s):
    if not isinstance(s,str) or not NUM.fullmatch(s):raise ValueError("nonnegative bounded rational required")
    return F(s)
def load(s):
    if len(s)>65536:raise ValueError("input size")
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    def bad(_):raise ValueError("nonfinite")
    return json.loads(s,object_pairs_hook=pairs,parse_constant=bad)
def rounded(x,m):
    q,r=divmod(x.numerator,x.denominator)
    return q+int(2*r>x.denominator or 2*r==x.denominator and (m=="half_up" or q%2))
def fmt(n,p):
    s=str(n).zfill(p+1);return s if p==0 else s[:-p]+"."+s[-p:]
def evaluate(d):
    if not isinstance(d,dict) or set(d)!={"categories","places","mode"}:raise ValueError("schema")
    p,m=d["places"],d["mode"]
    if type(p)is not int or not 0<=p<=12 or m not in ("half_even","half_up"):raise ValueError("policy")
    rows=d["categories"]
    if not isinstance(rows,list) or not 1<=len(rows)<=64:raise ValueError("1–64 categories")
    seen=set();x=[]
    for r in rows:
        if not isinstance(r,dict) or set(r)!={"id","length"} or not isinstance(r["id"],str) or not ID.fullmatch(r["id"]) or r["id"] in seen:raise ValueError("unique category ID")
        seen.add(r["id"]);v=parse(r["length"]);x.append((r["id"],v))
    factor=10**p;total=sum((v for _,v in x),F(0));target=rounded(total*factor,m)
    floors=[int(v*factor) for _,v in x];left=target-sum(floors)
    order=sorted(range(len(x)),key=lambda i:(-(x[i][1]*factor-floors[i]),x[i][0]))
    allocated=set(order[:left]);out=[]
    for i,(k,v) in enumerate(x):
        n=floors[i]+int(i in allocated);ind=rounded(v*factor,m)
        out.append(dict(id=k,length=str(v),display=fmt(n,p),independent_display=fmt(ind,p),display_minus_exact=str(F(n,factor)-v),received_remainder=i in allocated))
    return dict(categories=out,total=str(total),total_display=fmt(target,p),independent_sum_display=fmt(sum(rounded(v*factor,m) for _,v in x),p),places=p,mode=m,scope="Conserved rounded display of supplied disjoint abstract category lengths; exact lengths unchanged. No inferred or physical quantities.")
def main():
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
