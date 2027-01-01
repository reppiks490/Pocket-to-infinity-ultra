"""Exact difference of two supplied abstract piecewise-linear curves."""
import json,re,sys
from fractions import Fraction as F
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|[0-9]{1,12}/[1-9][0-9]{0,11})\Z')
def parse(v):
    if not isinstance(v,str) or not NUM.fullmatch(v):raise ValueError("bounded rational string required")
    return F(v)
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
def nodes(v):
    if not isinstance(v,list) or not 2<=len(v)<=32 or any(not isinstance(x,list) or len(x)!=2 for x in v):raise ValueError("2–32 x/y pairs required")
    a=[tuple(map(parse,x)) for x in v]
    if any(x[0]>=y[0] for x,y in zip(a,a[1:])):raise ValueError("x must strictly increase")
    return a
def value(seg,x):
    (a,y),(b,z)=seg
    return y+(z-y)*(x-a)/(b-a)
def segments(a):return list(zip(a,a[1:]))
def compare_segments(a,b):
    out=[];signed=absolute=length=F(0)
    for u in a:
        for v in b:
            lo=max(u[0][0],v[0][0]);hi=min(u[1][0],v[1][0])
            if lo>=hi:continue
            d0=value(u,lo)-value(v,lo);d1=value(u,hi)-value(v,hi);w=hi-lo
            area=w*(d0+d1)/2;root=None
            if d0*d1<0:
                root=lo+w*abs(d0)/(abs(d0)+abs(d1))
                abs_area=((root-lo)*abs(d0)+(hi-root)*abs(d1))/2
            else:abs_area=w*(abs(d0)+abs(d1))/2
            out.append({"start":str(lo),"end":str(hi),"difference_start":str(d0),"difference_end":str(d1),"signed_area":str(area),"absolute_area":str(abs_area),"interior_crossing":str(root) if root is not None else None})
            signed+=area;absolute+=abs_area;length+=w
    out.sort(key=lambda x:F(x["start"]))
    return {"segments":out,"compared_length":str(length),"signed_area":str(signed) if out else None,"absolute_area":str(absolute) if out else None,"mean_absolute_difference":str(absolute/length) if length else None,"scope":"Exact linear interpolation on common continuous supplied abstract intervals only; no extrapolation or physical interpretation."}
def evaluate(d):
    if not isinstance(d,dict) or set(d)!={"left","right"}:raise ValueError("left/right required")
    a,b=nodes(d["left"]),nodes(d["right"])
    lo=max(a[0][0],b[0][0]);hi=min(a[-1][0],b[-1][0])
    result=compare_segments(segments(a),segments(b))
    status="interval" if lo<hi else "point_only" if lo==hi else "disjoint"
    point=None
    if status=="point_only":
        s=next(x for x in segments(a) if x[0][0]<=lo<=x[1][0]);t=next(x for x in segments(b) if x[0][0]<=lo<=x[1][0])
        point={"x":str(lo),"difference":str(value(s,lo)-value(t,lo))}
    return {**result,"overlap_status":status,"overlap_start":str(lo) if lo<=hi else None,"overlap_end":str(hi) if lo<=hi else None,"point":point}
def main():
    try:print(json.dumps(evaluate(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
