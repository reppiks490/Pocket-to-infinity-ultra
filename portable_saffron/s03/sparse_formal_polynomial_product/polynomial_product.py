"""Exact finite formal polynomial coefficient multiplication; abstract algebra only."""
import json,re,sys
from fractions import Fraction as F
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(v):
    if not isinstance(v,str) or not NUM.fullmatch(v):raise ValueError("bounded rational string required")
    return F(v)
def seq(v):
    if not isinstance(v,list) or not 1<=len(v)<=32:raise ValueError("1–32 coefficients required")
    return list(map(parse,v))
def load(s):
    if len(s)>65536:raise ValueError("input too large")
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    def bad(_):raise ValueError("nonfinite")
    return json.loads(s,object_pairs_hook=pairs,parse_constant=bad)
def multiply(a,b):
    result=[F(0)]*(len(a)+len(b)-1);counts=[0]*len(result)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            result[i+j]+=x*y;counts[i+j]+=1
    return result,counts
def evaluate(d):
    if not isinstance(d,dict) or set(d)!={"left","right"}:raise ValueError("left/right required")
    a,b=seq(d["left"]),seq(d["right"]);v,c=multiply(a,b)
    return {"convention":"ascending formal degree; full coefficient array, trailing zeros preserved","left":[str(x) for x in a],"right":[str(x) for x in b],"coefficients":[str(x) for x in v],"term_counts":c,"total_terms":sum(c),"sum_coefficients":str(sum(v)),"degree":next((i for i in reversed(range(len(v))) if v[i]),None)}
def main():
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
