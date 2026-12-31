"""Exact paired constant-support scientific measurement comparison on UTC bins."""
import json,sys,re
from decimal import Decimal,InvalidOperation
from fractions import Fraction
import duration_weighted as dwelling
import duration_rollup as retained
MAX_INPUT=8*1024*1024
MAX_ROWS=20000
def need(ok,reason):dwelling.require(ok,reason)
def fields(v,keys,reason):dwelling.fields(v,keys,reason)
def parse_side(s,name,start,end):
    fields(s,("unit","value_semantics","intervals"),name+"_schema")
    need(s["value_semantics"]=="constant","constant_support_required")
    need(type(s["unit"]) is str and re.fullmatch(r"[A-Za-z0-9_./%*^ -]{1,48}",s["unit"]) is not None,"unit_invalid")
    rows=s["intervals"];need(type(rows) is list and len(rows)<=MAX_ROWS,name+"_interval_limit")
    out=[]
    for r in rows:
        fields(r,("start","end","value"),"interval_schema")
        a,b=dwelling.instant(r["start"]),dwelling.instant(r["end"])
        need(start<=a<b<=end,name+"_interval_outside_range")
        dwelling.exact(r["value"])
        out.append((a,b,r["value"]))
    out.sort(key=lambda x:x[0])
    need(all(a>=out[i-1][1] for i,(a,_,_) in enumerate(out) if i),name+"_interval_overlap")
    return out
def paired(q):
    fields(q,("start","end","target_seconds","rollup_seconds","left","right"),"request_schema")
    a,b=dwelling.instant(q["start"]),dwelling.instant(q["end"]);w=q["target_seconds"]
    need(type(w) is int and 1<=w<=dwelling.MAX_SECONDS,"resolution_invalid")
    need(b>a and a%w==b%w==0,"range_alignment")
    n=(b-a)//w;need(n<=dwelling.MAX_BINS,"bin_limit")
    W=q["rollup_seconds"]
    need(W is None or (type(W) is int and w<W<=dwelling.MAX_SECONDS and W%w==0 and a%W==b%W==0),"rollup_alignment")
    l,r=parse_side(q["left"],"left",a,b),parse_side(q["right"],"right",a,b)
    need(len(l)+len(r)<=MAX_ROWS,"combined_interval_limit")
    need(q["left"]["unit"]==q["right"]["unit"],"unit_mismatch")
    points=set(range(a,b+1,w))
    for s in (l,r):
        for x,y,_ in s:points.update((x,y))
    points=sorted(points);states=[[0,0,0,0] for _ in range(n)];pair=[[],[]]
    il=ir=0
    for x,y in zip(points,points[1:]):
        while il<len(l) and l[il][1]<=x:il+=1
        while ir<len(r) and r[ir][1]<=x:ir+=1
        left=il<len(l) and l[il][0]<=x<l[il][1]
        right=ir<len(r) and r[ir][0]<=x<r[ir][1]
        state=0 if left and right else 1 if left else 2 if right else 3
        states[(x-a)//w][state]+=y-x
        if state==0:
            for ix,v in enumerate((l[il][2],r[ir][2])):
                pair[ix].append({"start":dwelling.fmt(x),"end":dwelling.fmt(y),"value":v})
    # Exact pinned upstream functions process only paired known-support segments.
    base={"start":q["start"],"end":q["end"],"target_seconds":w,"value_semantics":"constant","coverage_policy":"report"}
    receipts=[dwelling.coarsen(dict(base,intervals=s)) for s in pair]
    def emit(st,lb,rb):
        c,lo,ro,z=st;v1=Fraction(lb["value_seconds"]);v2=Fraction(rb["value_seconds"])
        need(c==lb["covered_seconds"]==rb["covered_seconds"],"upstream_common_coverage_mismatch")
        need(c+lo+ro+z==lb["duration_seconds"]==rb["duration_seconds"],"duration_partition_failure")
        return {"duration_seconds":sum(st),"common_seconds":c,"left_only_seconds":lo,"right_only_seconds":ro,"neither_seconds":z,
                "left_common_value_seconds":str(v1),"right_common_value_seconds":str(v2),"difference_value_seconds":str(v1-v2),
                "common_mean_difference":str((v1-v2)/c) if c else None}
    def sum_states(seq):return [sum(s[i] for s in seq) for i in range(4)]
    ll,rr=receipts
    bins=[{"start":lb["start"],"end":lb["end"],**emit(s,lb,rb)} for s,lb,rb in zip(states,ll["bins"],rr["bins"])]
    total=sum_states(states)
    summary=emit(total,ll["summary"],rr["summary"])
    checks={"left_support_conserved":total[0]+total[1]==sum(y-x for x,y,_ in l),
            "right_support_conserved":total[0]+total[2]==sum(y-x for x,y,_ in r),
            "duration_partition_exact":sum(total)==b-a,
            "difference_integral_conserved":sum((Fraction(x["difference_value_seconds"]) for x in bins),Fraction(0))==Fraction(summary["difference_value_seconds"]),
            "upstream_checks_true":all(all(x["summary"]["checks"].values()) for x in receipts)}
    roll=None
    if W is not None:
        rl,rrr=[retained.rollup({"report":x,"target_seconds":W}) for x in receipts];f=W//w
        rbins=[{"start":lb["start"],"end":lb["end"],**emit(sum_states(states[i*f:(i+1)*f]),lb,rb)} for i,(lb,rb) in enumerate(zip(rl["bins"],rrr["bins"]))]
        checks["rollup_exact"]=emit(total,rl["summary"],rrr["summary"])==summary and sum((Fraction(x["difference_value_seconds"]) for x in rbins),Fraction(0))==Fraction(summary["difference_value_seconds"])
        roll={"target_seconds":W,"bins":rbins}
    need(all(checks.values()),"conservation_failure")
    return {"unit":q["left"]["unit"],"difference_order":"left_minus_right","value_semantics":"constant","target_seconds":w,"bins":bins,"summary":summary,"rollup":roll,"checks":checks}
def main():
    def emit(x,rc):print(json.dumps(x,sort_keys=True,separators=(",",":")));return rc
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT,"input_limit")
        q=json.loads(raw.decode("utf-8"),parse_float=Decimal,object_pairs_hook=dwelling.unique,parse_constant=lambda _:(_ for _ in ()).throw(dwelling.Refusal("nonfinite")))
        return emit(paired(q),0)
    except (dwelling.Refusal,retained.Refusal) as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,UnicodeError,RecursionError,InvalidOperation,OverflowError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
