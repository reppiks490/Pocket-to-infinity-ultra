"""Exact marginal rebin mass bounds, no within-bin distribution assumption."""
import json,re,sys
from fractions import Fraction as F
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(x):
    if not isinstance(x,str) or not NUM.fullmatch(x):raise ValueError("bounded rational required")
    return F(x)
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
def edges(v):
    if not isinstance(v,list) or not 2<=len(v)<=33:raise ValueError("2–33 edges required")
    a=list(map(parse,v))
    if any(x>=y for x,y in zip(a,a[1:])):raise ValueError("edges strictly increasing")
    return a
def calculate(a,b,m):
    if a[0]!=b[0] or a[-1]!=b[-1]:raise ValueError("same domain required")
    if len(m)!=len(a)-1 or any(v<0 for v in m):raise ValueError("nonnegative source mass per bin")
    total=sum(m,F(0));src=[];dst=[]
    for i,(x,y,v) in enumerate(zip(a,a[1:],m)):
        j=[j for j,(l,r) in enumerate(zip(b,b[1:])) if max(x,l)<min(y,r)]
        src.append(dict(index=i,start=str(x),end=str(y),mass=str(v),possible_targets=j))
    for j,(l,r) in enumerate(zip(b,b[1:])):
        possible=[s["index"] for s in src if j in s["possible_targets"]]
        forced=[i for i in possible if len(src[i]["possible_targets"])==1]
        lo=sum((m[i] for i in forced),F(0));hi=sum((m[i] for i in possible),F(0))
        dst.append(dict(index=j,start=str(l),end=str(r),lower=str(lo),upper=str(hi),exact=str(lo) if lo==hi else None,forced_sources=forced,possible_sources=possible))
    return dict(source_edges=list(map(str,a)),target_edges=list(map(str,b)),total_mass=str(total),source_bins=src,target_bins=dst,all_exact=all(x["exact"] is not None for x in dst),scope="Marginal attainable nonnegative mass bounds under arbitrary placement within supplied half-open source bins; individual extrema need not coexist. No uniformity, actual values, or physical/time interpretation.")
def evaluate(d):
    if not isinstance(d,dict) or set(d)!={"source_edges","target_edges","mass"} or not isinstance(d["mass"],list):raise ValueError("schema")
    return calculate(edges(d["source_edges"]),edges(d["target_edges"]),list(map(parse,d["mass"])))
def main():
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
