"""Exact half-open abstract categorical coverage comparison."""
import json,re,sys
from fractions import Fraction as F
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}\Z')
CLASSES=("both_match","both_differ","left_only","right_only","neither")
def parse(s):
    if not isinstance(s,str) or not NUM.fullmatch(s):raise ValueError("bounded rational required")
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
def domain(v):
    if not isinstance(v,list) or len(v)!=2:raise ValueError("domain pair")
    a,b=map(parse,v)
    if a>=b:raise ValueError("positive domain")
    return a,b
def parse_side(v,lo,hi):
    if not isinstance(v,list) or len(v)>32:raise ValueError("0–32 intervals")
    out=[]
    for r in v:
        if not isinstance(r,dict) or set(r)!={"start","end","label"} or not isinstance(r["label"],str) or not ID.fullmatch(r["label"]):raise ValueError("interval schema/label")
        a,b=map(parse,(r["start"],r["end"]))
        if not lo<=a<b<=hi:raise ValueError("interval out of domain")
        out.append((a,b,r["label"]))
    out.sort()
    if any(u[1]>v[0] for u,v in zip(out,out[1:])):raise ValueError("overlapping same-side intervals")
    return out
def partition(lo,hi,a,b):
    grid=sorted({lo,hi}|{x for l,r,_ in a+b for x in (l,r)})
    def at(s,x):return next((k for l,r,k in s if l<=x<r),None)
    totals=dict.fromkeys(CLASSES,F(0));rows=[]
    for x,y in zip(grid,grid[1:]):
        u,v=at(a,x),at(b,x);w=y-x
        k=("both_match" if u==v else "both_differ") if u is not None and v is not None else "left_only" if u is not None else "right_only" if v is not None else "neither"
        totals[k]+=w;rows.append(dict(start=str(x),end=str(y),length=str(w),left=u,right=v,category=k))
    joint=totals["both_match"]+totals["both_differ"]
    return dict(domain=[str(lo),str(hi)],domain_length=str(hi-lo),categories=[{"id":k,"length":str(v)} for k,v in totals.items()],joint_known_length=str(joint),match_fraction_given_joint=str(totals["both_match"]/joint) if joint else None,segments=rows,scope="Half-open abstract domain; absent coverage is unknown, not a category match. No interpolation or physical/time interpretation.")
def evaluate(d):
    if not isinstance(d,dict) or set(d)!={"domain","left","right"}:raise ValueError("schema")
    lo,hi=domain(d["domain"])
    return partition(lo,hi,parse_side(d["left"],lo,hi),parse_side(d["right"],lo,hi))
def main():
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
