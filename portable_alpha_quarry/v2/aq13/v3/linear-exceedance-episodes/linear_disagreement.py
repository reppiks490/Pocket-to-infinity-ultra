"""Exact modeled-linear paired watershed disagreement, fixed prior AQ13 composition."""
import sys,json,hashlib
from fractions import Fraction as F
import watershed
import discharge_volume as source
def need(ok,e):source.require(ok,e)
def fmt(x):return source.q(x)
def value(seg,t):
    a,b,v,w=seg;need(a<=t<=b,"subinterval_outside_segment")
    return v+(w-v)*source.sec(t-a)/source.sec(b-a)
def moments(a,b,d0,d1):
    T=source.sec(b-a);signed=T*(d0+d1)/2;sq=T*(d0*d0+d0*d1+d1*d1)/3
    cross=None
    if d0*d1<0:
        cross=T*abs(d0)/(abs(d0)+abs(d1))
        before=abs(d0)*cross/2;after=abs(d1)*(T-cross)/2
        pos,neg=(before,after) if d0>0 else (after,before)
        need(0<cross<T and d0+(d1-d0)*cross/T==0,"zero_crossing_invariant")
    else:
        pos,neg=max(signed,F(0)),max(-signed,F(0))
    need(signed==pos-neg and sq>=0 and (pos+neg)**2<=sq*T,"moment_invariant")
    return T,pos,neg,signed,sq,cross
def calculate(req):
    # Actual pinned V3-A validates all synthetic inputs, admission, units and modeled volumes.
    original=watershed.calculate(req);start,end=source.timestamp(req["start"]),source.timestamp(req["end"]);gap=req["max_gap_seconds"]
    _,l=watershed.prepare(req["left"],start,end,gap);_,r=watershed.prepare(req["right"],start,end,gap)
    i=j=0;T=P=N=S=Q=F(0);out=[]
    while i<len(l) and j<len(r):
        ls,rs=l[i],r[j];a,b=max(ls[0],rs[0]),min(ls[1],rs[1])
        if a<b:
            d0=value(ls,a)-value(rs,a);d1=value(ls,b)-value(rs,b)
            t,p,n,s,z,cross=moments(a,b,d0,d1);T+=t;P+=p;N+=n;S+=s;Q+=z
            out.append({"start":source.at(a),"end":source.at(b),"duration_seconds_exact":fmt(t),"start_rate_difference_m3_s_exact":fmt(d0),"end_rate_difference_m3_s_exact":fmt(d1),
                "zero_crossing_seconds_from_start_exact":fmt(cross) if cross is not None else None,"positive_volume_m3_exact":fmt(p),"negative_volume_magnitude_m3_exact":fmt(n),
                "signed_volume_m3_exact":fmt(s),"absolute_volume_m3_exact":fmt(p+n),"squared_disagreement_integral_exact":fmt(z)})
        if ls[1]<=rs[1]:i+=1
        if rs[1]<=ls[1]:j+=1
    common=[x for x in original["intervals"] if x["support"]=="common"]
    need(len(common)==len(out),"paired_partition_mismatch")
    for a,b in zip(common,out):
        need(a["start"]==b["start"] and a["end"]==b["end"] and F(a["left_volume_m3_exact"])-F(a["right_volume_m3_exact"])==F(b["signed_volume_m3_exact"]),"paired_interval_mismatch")
    c=original["comparison"];checks={"paired_support_exact":T==F(c["common_seconds_exact"]),"paired_signed_exact":S==(F(c["difference_m3_exact"]) if c["difference_m3_exact"] is not None else 0),
        "signed_lobes_conserved":S==P-N,"absolute_lobes_conserved":P+N==sum((F(x["absolute_volume_m3_exact"]) for x in out),F(0)),
        "squared_moment_conserved":Q==sum((F(x["squared_disagreement_integral_exact"]) for x in out),F(0)),"upstream_checks_true":all(original["checks"].values())}
    need(all(checks.values()),"conservation_failure")
    summary={"common_seconds_exact":fmt(T),"positive_volume_m3_exact":fmt(P),"negative_volume_magnitude_m3_exact":fmt(N),"signed_volume_m3_exact":fmt(S),"absolute_volume_m3_exact":fmt(P+N),
        "squared_disagreement_integral_exact":fmt(Q),"mae_rate_m3_s_exact":fmt((P+N)/T) if T else None,"mse_rate_squared_exact":fmt(Q/T) if T else None,
        "signed_cancellation_volume_m3_exact":fmt(P+N-abs(S)),"interior_zero_crossing_count":sum(x["zero_crossing_seconds_from_start_exact"] is not None for x in out)}
    return {"schema":"aq13.linear-disagreement.v1","model":"linear_between_adjacent_accepted_samples","rate_unit":"m3/s","volume_unit":"m3","squared_integral_unit":"m6/s","mse_unit":"m6/s2",
        "casebook_receipt":original,"casebook_receipt_sha256":hashlib.sha256(watershed.canon(original)).hexdigest(),"common_intervals":out,"summary":summary,"checks":checks,
        "scope":"Synthetic explicitly modeled linear discharge on common support only. Exact rational crossing offset, no fabricated timestamp or finer observation; no extrapolation, interval-average or constant-support conversion, operational inference, water balance or confidence. Empty common support has zero integrated accounting, undefined means."}
def main():
    try:
        raw=sys.stdin.buffer.read(524289);need(len(raw)<=524288,"input_limit")
        q=json.loads(raw.decode("utf-8"),object_pairs_hook=source.unique,parse_constant=source.bad)
        print(json.dumps(calculate(q),sort_keys=True,allow_nan=False,separators=(",",":")));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError) as e:print(json.dumps({"error":str(e)},separators=(",",":")));return 2
if __name__=="__main__":sys.exit(main())
