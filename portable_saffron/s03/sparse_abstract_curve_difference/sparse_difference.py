"""Sparse common abstract curve comparison without bridging missing knots."""
import json,sys
from fractions import Fraction as F
from curve_difference import parse,load,compare_segments,value
from difference_display import settings,present,cell
STATES=("absent","null","blank","invalid","observed")
def side(v,name):
    if not isinstance(v,list) or not 2<=len(v)<=32:raise ValueError("2–32 knots required")
    records=[];parsed=[];counts=dict.fromkeys(STATES,0)
    for row in v:
        if not isinstance(row,dict) or set(row)-{"x","y"} or "x" not in row:raise ValueError("x required, y optional")
        x=parse(row["x"]);raw=row.get("y");y=None
        if parsed and x<=parsed[-1][0]:raise ValueError("x strictly increasing")
        if "y" not in row:s="absent"
        elif raw is None:s="null"
        elif isinstance(raw,str) and not raw.strip():s="blank"
        else:
            try:y=parse(raw);s="observed"
            except ValueError:s="invalid"
        counts[s]+=1;parsed.append((x,y))
        records.append({"side":name,"x":str(x),"present":"y" in row,"raw_y":raw,"state":s,"y":str(y) if y is not None else None})
    seg=[(a,b) for a,b in zip(parsed,parsed[1:]) if a[1] is not None and b[1] is not None]
    return parsed,seg,records,counts
def point_at(nodes,seg,x):
    for a,y in nodes:
        if a==x:return y
    for s in seg:
        if s[0][0]<x<s[1][0]:return value(s,x)
    return None
def sparse(d):
    if not isinstance(d,dict) or set(d)!={"left","right","places","mode"}:raise ValueError("invalid input")
    p,m=d["places"],d["mode"];settings(p,m)
    a,sa,ra,ca=side(d["left"],"left");b,sb,rb,cb=side(d["right"],"right")
    lo=max(a[0][0],b[0][0]);hi=min(a[-1][0],b[-1][0]);common=max(F(0),hi-lo)
    r=present(compare_segments(sa,sb),p,m);known=F(r["compared_length"])
    status="interval" if lo<hi else "point_only" if lo==hi else "disjoint"
    point=None
    if status=="point_only":
        u,v=point_at(a,sa,lo),point_at(b,sb,lo)
        if u is not None and v is not None:point={"x":str(lo),"difference":str(u-v),"display":cell(str(u-v),p,m)}
    complete=(status=="interval" and known==common)
    return {"input_records":ra+rb,"left_counts":ca,"right_counts":cb,"declared_overlap_status":status,"declared_overlap_start":str(lo) if lo<=hi else None,"declared_overlap_end":str(hi) if lo<=hi else None,"declared_common_length":str(common),"known_compared_length":str(known),"uncovered_common_length":str(common-known),"complete_interval":complete,"point":point,"known_comparison":r,"full_signed_area":r["signed_area"] if complete else None,"full_absolute_area":r["absolute_area"] if complete else None,"full_mean_absolute_difference":r["mean_absolute_difference"] if complete else None,"places":p,"mode":m,"scope":"Adjacent valid knot pairs only; no bridging or extrapolation; partial comparison is not complete common-domain area."}
def main():
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
