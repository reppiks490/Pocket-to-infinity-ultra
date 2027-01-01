"""Exact descriptive reference for synthetic abstract nonnegative mass tables."""
import json,re,sys
from fractions import Fraction as F
ID=re.compile(r'[A-Za-z0-9_-]{1,32}\Z',re.ASCII)
NUM=re.compile(r'(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def labels(x):
    if not isinstance(x,list) or not 1<=len(x)<=8 or any(not isinstance(v,str) or not ID.fullmatch(v) for v in x) or len(set(x))!=len(x):raise ValueError("1–8 distinct abstract labels per axis")
    return x
def parse(x):
    if not isinstance(x,str) or not NUM.fullmatch(x):raise ValueError("nonnegative rational string required")
    return F(x)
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
def evaluate(d):
    if not isinstance(d,dict) or set(d)!={"rows","columns","values"}:raise ValueError("rows, columns, values required")
    rows,cols=labels(d["rows"]),labels(d["columns"]);raw=d["values"]
    if not isinstance(raw,list) or len(raw)!=len(rows) or any(not isinstance(r,list) or len(r)!=len(cols) for r in raw):raise ValueError("rectangular table required")
    v=[list(map(parse,r)) for r in raw];rs=[sum(x,F(0)) for x in v];cs=[sum(x,F(0)) for x in zip(*v)];total=sum(rs,F(0))
    cells=[];l1=F(0)
    for i,r in enumerate(rows):
        for j,c in enumerate(cols):
            x=v[i][j];ref=rs[i]*cs[j]/total if total else None;delta=x-ref if ref is not None else None
            if delta is not None:l1+=abs(delta)
            cells.append({"row":r,"column":c,"mass":str(x),"reference":str(ref) if ref is not None else None,"difference":str(delta) if delta is not None else None})
    return {"rows":rows,"columns":cols,"row_totals":{r:str(x) for r,x in zip(rows,rs)},"column_totals":{c:str(x) for c,x in zip(cols,cs)},"total":str(total),"reference_defined":bool(total),"cells":cells,"absolute_difference_sum":str(l1) if total else None,"normalized_half_l1":str(l1/(2*total)) if total else None,"scope":"Descriptive product-of-marginals reference only; no statistical inference, probability, causality or population claim."}
def main():
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
