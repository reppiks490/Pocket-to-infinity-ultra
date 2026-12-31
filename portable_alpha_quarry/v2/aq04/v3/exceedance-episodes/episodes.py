"""Fixed common-known-constant support discrepancy episodes and duration qualification."""
import sys,json,hashlib
from decimal import Decimal,InvalidOperation
from fractions import Fraction as F
import disagreement
import paired
import duration_weighted as dwelling
import duration_rollup as retained
def need(ok,e):dwelling.require(ok,e)
def sum_state(rows):return [sum(x[i] for x in rows) for i in range(5)]
def emit(st,ref,pa):
    below,equal,above,qualified,ab=st;c=below+equal+above
    need(c==ref["common_seconds"]==pa["common_seconds"] and ab==F(ref["absolute_integral"]),"disagreement_receipt_mismatch")
    need(0<=qualified<=above and c+pa["left_only_seconds"]+pa["right_only_seconds"]+pa["neither_seconds"]==pa["duration_seconds"],"duration_partition_failure")
    return {"common_seconds":c,"below_seconds":below,"equal_seconds":equal,"above_seconds":above,"qualifying_above_seconds":qualified,"nonqualifying_above_seconds":above-qualified,
      "left_only_seconds":pa["left_only_seconds"],"right_only_seconds":pa["right_only_seconds"],"neither_seconds":pa["neither_seconds"],"absolute_integral":str(ab)}
def calculate(q):
    paired.fields(q,("paired_request","tolerance","minimum_duration_seconds"),"request_schema")
    tol=dwelling.exact(q["tolerance"]);need(tol>=0,"negative_tolerance")
    duration=q["minimum_duration_seconds"];need(type(duration) is int and 1<=duration<=dwelling.MAX_SECONDS,"duration_threshold_invalid")
    p=q["paired_request"];original=disagreement.calculate(p);pa=original["paired_receipt"]
    a,b=dwelling.instant(p["start"]),dwelling.instant(p["end"]);w=p["target_seconds"];W=p["rollup_seconds"]
    l,r=paired.parse_side(p["left"],"left",a,b),paired.parse_side(p["right"],"right",a,b)
    st=[[0,0,0,0,F(0)] for _ in original["bins"]];runs=[];i=j=0
    def clip(x,y):
        while x<y:
            k=(x-a)//w;z=min(y,a+(k+1)*w);yield k,z-x;x=z
    while i<len(l) and j<len(r):
        la,lb,lv=l[i];ra,rb,rv=r[j];x,y=max(la,ra),min(lb,rb)
        if x<y:
            d=abs(dwelling.exact(lv)-dwelling.exact(rv));category=0 if d<tol else 1 if d==tol else 2
            if category==2:
                if runs and runs[-1][1]==x:runs[-1][1]=y
                else:runs.append([x,y])
            for k,n in clip(x,y):st[k][category]+=n;st[k][4]+=d*n
        if lb<=rb:i+=1
        if rb<=lb:j+=1
    episodes=[]
    for x,y in runs:
        n=y-x;qual=n>=duration
        episodes.append({"start":dwelling.fmt(x),"end":dwelling.fmt(y),"duration_seconds":n,"qualifies":qual})
        if qual:
            for k,v in clip(x,y):st[k][3]+=v
    bins=[{"start":ref["start"],"end":ref["end"],**emit(row,ref,old)} for row,ref,old in zip(st,original["bins"],pa["bins"])]
    total=sum_state(st);summary=emit(total,original["summary"],pa["summary"])
    checks={"known_support_exact":True,"absolute_integrals_exact":True,"above_episodes_conserved":sum(x["duration_seconds"] for x in episodes)==summary["above_seconds"],
            "qualified_duration_conserved":sum(x["duration_seconds"] for x in episodes if x["qualifies"])==summary["qualifying_above_seconds"],
            "episode_separation":all(runs[i][0]>runs[i-1][1] for i in range(1,len(runs))),
            "per_bin_partition_conserved":sum(x["common_seconds"] for x in bins)==summary["common_seconds"],
            "upstream_checks_true":all(original["checks"].values()) and all(pa["checks"].values())}
    roll=None
    if W is not None:
        f=W//w;group=[sum_state(st[i:i+f]) for i in range(0,len(st),f)]
        rbins=[{"start":ref["start"],"end":ref["end"],**emit(row,ref,old)} for row,ref,old in zip(group,original["rollup"]["bins"],pa["rollup"]["bins"])]
        checks["rollup_conserved"]=sum_state(group)==total and sum(x["qualifying_above_seconds"] for x in rbins)==summary["qualifying_above_seconds"]
        roll={"target_seconds":W,"bins":rbins}
    need(all(checks.values()),"conservation_failure")
    summary["episode_count"]=len(episodes);summary["qualifying_episode_count"]=sum(x["qualifies"] for x in episodes)
    summary["longest_episode_seconds"]=max((x["duration_seconds"] for x in episodes),default=0)
    canonical=json.dumps(original,sort_keys=True,separators=(",",":")).encode()
    return {"schema":"aq04.constant-exceedance-episodes.v1","unit":original["unit"],"value_semantics":"constant","target_seconds":w,"tolerance_exact":str(tol),"minimum_duration_seconds":duration,"episodes":episodes,
       "bins":bins,"summary":summary,"rollup":roll,"checks":checks,"disagreement_receipt_sha256":hashlib.sha256(canonical).hexdigest(),"paired_receipt_sha256":original["paired_receipt_sha256"],
       "scope":"Strict absolute discrepancy > tolerance on known common constant support only. Whole in-window episode qualifies at inclusive minimum duration, clipped per bin without requalification. Equality and unknown gaps break runs, no observations inferred beyond declared support/window and no prediction or alert action."}
def main():
    def emit(x,rc):print(json.dumps(x,sort_keys=True,separators=(",",":")));return rc
    try:
        raw=sys.stdin.buffer.read(paired.MAX_INPUT+1);need(len(raw)<=paired.MAX_INPUT,"input_limit")
        q=json.loads(raw.decode("utf-8"),parse_float=Decimal,object_pairs_hook=dwelling.unique,parse_constant=lambda _:(_ for _ in ()).throw(dwelling.Refusal("nonfinite")))
        return emit(calculate(q),0)
    except (dwelling.Refusal,retained.Refusal) as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,UnicodeError,RecursionError,InvalidOperation,OverflowError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
