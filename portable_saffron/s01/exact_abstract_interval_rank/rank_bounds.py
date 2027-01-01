"""Exact marginal competition-rank bounds for independent abstract intervals."""
import json,re,sys
from fractions import Fraction as F
ID=re.compile(r'[A-Za-z0-9_-]{1,32}\Z')
NUM=re.compile(r'[+-]?(?:\d{1,64}(?:\.\d{1,64})?|\d{1,64}/[1-9]\d{0,63})\Z',re.ASCII)
def parse(x):
    if not isinstance(x,str) or not NUM.fullmatch(x): raise ValueError("rational string required")
    return F(x)
def interval(x):
    if not isinstance(x,list) or len(x)!=2: raise ValueError("interval pair required")
    a,b=map(parse,x)
    if a>b: raise ValueError("reversed interval")
    return a,b
def calculate(data):
    if not isinstance(data,dict) or set(data)!={"items"} or not isinstance(data["items"],dict): raise ValueError("items mapping required")
    items=data["items"]
    if not 1<=len(items)<=64 or any(not isinstance(k,str) or not ID.fullmatch(k) for k in items): raise ValueError("1–64 abstract IDs required")
    v={k:interval(x) for k,x in sorted(items.items())}
    out={}
    for k,(a,b) in v.items():
        other=[(c,d) for j,(c,d) in v.items() if j!=k]
        lo=1+sum(d<a for c,d in other)
        hi=1+sum(c<b for c,d in other)
        out[k]={"low":str(a),"high":str(b),"rank_min":lo,"rank_max":hi,
                "certain_strictly_lower":lo-1,"possible_strictly_lower":hi-1,
                "possible_ties":sum(max(a,c)<=min(b,d) for c,d in other),
                "certain_ties":sum(a==b==c==d for c,d in other)}
    return {"semantics":"ascending competition rank: 1 + count strictly lower; marginal bounds, not joint ordering","count":len(v),"items":out}
def load(s):
    if len(s)>65536: raise ValueError("input too large")
    def pairs(p):
        d={}
        for k,v in p:
            if k in d: raise ValueError("duplicate key")
            d[k]=v
        return d
    def invalid(_): raise ValueError("nonfinite")
    return json.loads(s,object_pairs_hook=pairs,parse_constant=invalid)
def main():
    try: print(json.dumps(calculate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e: print(str(e),file=sys.stderr); return 2
    return 0
if __name__=="__main__": raise SystemExit(main())
