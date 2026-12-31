"""Exact modeled-linear strict tolerance exceedance episodes, fixed AQ13 companion."""
import sys,json,hashlib
from fractions import Fraction as F
import linear_disagreement as linear
import watershed
import discharge_volume as source
def need(ok,e):source.require(ok,e)
def fmt(x):return source.q(x)
def decimal(s,reason):
    need(isinstance(s,str) and source.NUM.fullmatch(s) is not None,reason)
    return F(s)
def calculate(q):
    need(isinstance(q,dict) and set(q)=={"casebook_request","tolerance_m3_s","minimum_duration_seconds"},"request_schema")
    tol=decimal(q["tolerance_m3_s"],"tolerance_invalid");minimum=decimal(q["minimum_duration_seconds"],"duration_threshold_invalid")
    need(tol>=0,"negative_tolerance");need(0<minimum<=31*86400,"duration_threshold_invalid")
    p=q["casebook_request"];original=linear.calculate(p);prior=original["casebook_receipt"];start=source.timestamp(prior["window"]["start"])
    segments=[];runs=[];counts=[F(0)]*3;absolute=F(0)
    for row in original["common_intervals"]:
        a,b=source.timestamp(row["start"]),source.timestamp(row["end"]);T=source.sec(b-a);offset=source.sec(a-start)
        d0=F(row["start_rate_difference_m3_s_exact"]);d1=F(row["end_rate_difference_m3_s_exact"])
        slope=(d1-d0)/T
        cuts={F(0),T};threshold_points=set()
        if slope:
            for level in {-tol,tol,F(0)}:
                crossing=(level-d0)/slope
                if 0<crossing<T:cuts.add(crossing)
                if level in (-tol,tol) and 0<=crossing<T:threshold_points.add(crossing)
        pts=sorted(cuts);local=[F(0)]*3;local_abs=F(0)
        for x,y in zip(pts,pts[1:]):
            dv=d0+slope*(x+y)/2;cat=0 if abs(dv)<tol else 1 if abs(dv)==tol else 2
            local[cat]+=y-x
            # Zero is also an analytic cut (if interior), so absolute affine trapezoid is exact.
            local_abs+=(abs(d0+slope*x)+abs(d0+slope*y))*(y-x)/2
            if cat==2:
                aa,bb=offset+x,offset+y;inc=abs(d0+slope*x)>tol
                # Touching through an excluded threshold point is not a connected strict episode.
                if runs and runs[-1][1]==aa and inc:runs[-1][1]=bb
                else:runs.append([aa,bb,inc])
        need(sum(local)==T and T==F(row["duration_seconds_exact"]) and local_abs==F(row["absolute_volume_m3_exact"]),"common_segment_conservation")
        for k in range(3):counts[k]+=local[k]
        absolute+=local_abs
        segments.append({"start_offset_seconds_exact":fmt(offset),"end_offset_seconds_exact":fmt(offset+T),"below_seconds_exact":fmt(local[0]),"equal_seconds_exact":fmt(local[1]),"above_seconds_exact":fmt(local[2]),
                         "nonconstant_segment_threshold_offsets_from_window_start_exact":[fmt(offset+x) for x in sorted(threshold_points)]})
    episodes=[];qualified=F(0)
    for a,b,inc in runs:
        T=b-a;qual=T>=minimum
        if qual:qualified+=T
        episodes.append({"start_offset_seconds_exact":fmt(a),"end_offset_seconds_exact":fmt(b),"duration_seconds_exact":fmt(T),"start_included":inc,"end_included":False,"qualifies":qual})
    c=prior["comparison"];common=sum(counts)
    checks={"paired_common_duration_exact":common==F(original["summary"]["common_seconds_exact"])==F(c["common_seconds_exact"]),
        "paired_absolute_volume_exact":absolute==F(original["summary"]["absolute_volume_m3_exact"]),
        "episode_duration_exact":sum((b-a for a,b,_ in runs),F(0))==counts[2],
        "qualified_duration_exact":qualified==sum((b-a for a,b,_ in runs if b-a>=minimum),F(0)),
        "episode_separation_exact":all(runs[i][0]>runs[i-1][1] or (runs[i][0]==runs[i-1][1] and not runs[i][2]) for i in range(1,len(runs))),
        "upstream_checks_true":all(original["checks"].values()) and all(prior["checks"].values())}
    need(all(checks.values()),"episode_conservation_failure")
    summary={"common_seconds_exact":fmt(common),"below_seconds_exact":fmt(counts[0]),"equal_seconds_exact":fmt(counts[1]),"above_seconds_exact":fmt(counts[2]),
             "qualifying_above_seconds_exact":fmt(qualified),"nonqualifying_above_seconds_exact":fmt(counts[2]-qualified),"episode_count":len(episodes),"qualifying_episode_count":sum(e["qualifies"] for e in episodes),
             "longest_episode_seconds_exact":fmt(max((b-a for a,b,_ in runs),default=F(0))),
             "left_only_seconds_exact":c["left_only_seconds_exact"],"right_only_seconds_exact":c["right_only_seconds_exact"],"neither_seconds_exact":c["neither_seconds_exact"]}
    return {"schema":"aq13.linear-exceedance-episodes.v1","model":original["model"],"rate_unit":"m3/s","window":prior["window"],"offset_reference":"exact seconds from window.start UTC, not rounded timestamps",
            "tolerance_m3_s_exact":fmt(tol),"minimum_duration_seconds_exact":fmt(minimum),"summary":summary,"segments":segments,"episodes":episodes,"checks":checks,
            "linear_disagreement_receipt_sha256":hashlib.sha256(watershed.canon(original)).hexdigest(),"casebook_receipt_sha256":original["casebook_receipt_sha256"],
            "scope":"Synthetic explicitly modeled linear discharge common support only. Strict absolute rate > tolerance; isolated equality points have zero duration but can disconnect runs. Equality plateaus separate; half-open support, whole in-window duration qualifies at inclusive minimum. No extrapolation, finer observations, rounded crossing timestamp, operational alert, water balance, causal inference or confidence."}
def main():
    try:
        raw=sys.stdin.buffer.read(524289);need(len(raw)<=524288,"input_limit")
        q=json.loads(raw.decode("utf-8"),object_pairs_hook=source.unique,parse_constant=source.bad)
        print(json.dumps(calculate(q),sort_keys=True,allow_nan=False,separators=(",",":")));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError) as e:print(json.dumps({"error":str(e)},separators=(",",":")));return 2
if __name__=="__main__":sys.exit(main())
