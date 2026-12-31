"""AQ04 additive strict coarser aggregation of validated supplied AQ04 receipts."""
import datetime as dt,json,re,sys
from fractions import Fraction
MAX_BYTES=8*1024*1024
MAX_SECONDS=86400*366
MAX_BINS=10000
MAX_ROWS=100000
EPOCH=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
BF={"start","end","expected","observed","count","null_count","missing_count","sum","min","max","mean","first","last"}
SF={"expected","observed","count","null_count","missing_count","input_sum","output_sum","checks"}
RF={"bins","source_seconds","target_seconds","null_policy","missing_policy","summary"}
CF={"count_exact","grid_exact","null_exact","observed_exact","observed_partition_exact","sum_exact"}
COUNTS=("expected","observed","count","null_count","missing_count")
STATS=("sum","min","max","mean","first","last")
class Invalid(ValueError):pass
def require(test,code):
    if not test:raise Invalid(code)
def keys(x,k,code):
    require(isinstance(x,dict) and set(x)==k,code)
def num(x,limit,code):
    require(type(x)==int and 0<=x<=limit,code);return x
def res(x):
    require(type(x)==int and 1<=x<=MAX_SECONDS,"resolution_invalid");return x
def instant(s):
    require(isinstance(s,str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",s),"invalid_timestamp")
    try:d=dt.datetime.strptime(s,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:raise Invalid("invalid_timestamp")
    v=d-EPOCH;return v.days*86400+v.seconds
def fmt(s):return (EPOCH+dt.timedelta(seconds=s)).isoformat(timespec="seconds").replace("+00:00","Z")
def out(x):
    if x is None:return None
    return str(x.numerator) if x.denominator==1 else str(x.numerator)+"/"+str(x.denominator)
def frac(x):
    require(isinstance(x,str) and len(x)<=512 and re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?",x),"invalid_rational")
    f=Fraction(x);require(out(f)==x,"noncanonical_rational");return f
def details(b,exp,nullp,missp):
    keys(b,BF,"bin_schema")
    for k in COUNTS:num(b[k],max(MAX_SECONDS,MAX_ROWS),"invalid_count")
    n=b["count"]
    require(b["expected"]==exp and b["observed"]==n+b["null_count"] and b["expected"]==b["observed"]+b["missing_count"],"bin_count_partition")
    require(b["observed"]<=MAX_ROWS,"row_limit")
    require(nullp!="reject" or not b["null_count"],"null_policy_conflict")
    require(missp!="reject" or not b["missing_count"],"missing_policy_conflict")
    if n==0:
        require(all(b[k] is None for k in STATS),"empty_bin_statistics")
        return {k:None for k in STATS}
    v={k:frac(b[k]) for k in STATS}
    lo,hi,total,mean,first,last=(v[k] for k in ("min","max","sum","mean","first","last"))
    require(lo<=first<=hi and lo<=last<=hi and mean==total/n,"bin_statistic_inconsistent")
    if n==1:
        require(lo==hi==total==first==last,"singleton_statistics")
    else:
        required=[first,last]
        if lo not in required:required.append(lo)
        if hi not in required:required.append(hi)
        remaining=n-len(required)
        require(remaining>=0 and sum(required)+remaining*lo<=total<=sum(required)+remaining*hi,"bin_statistics_infeasible")
    return v
def rollup(req):
    keys(req,{"report","target_seconds"},"request_schema")
    r=req["report"];keys(r,RF,"report_schema")
    src,child,target=res(r["source_seconds"]),res(r["target_seconds"]),res(req["target_seconds"])
    require(child>=src and child%src==0 and target>child and target%child==0,"resolution_not_strictly_coarser_multiple")
    nullp,missp=r["null_policy"],r["missing_policy"]
    require(nullp in ("skip","reject") and missp in ("count","reject"),"policy_invalid")
    bins=r["bins"];require(isinstance(bins,list) and 1<=len(bins)<=MAX_BINS,"bin_limit")
    bstats=[];base=None;tot={k:0 for k in COUNTS};total=Fraction()
    for i,b in enumerate(bins):
        v=details(b,child//src,nullp,missp)
        start,end=instant(b["start"]),instant(b["end"])
        if base is None:base=start
        require(start==base+i*child and end==start+child and start%child==0,"child_bin_alignment")
        bstats.append(v)
        for k in COUNTS:tot[k]+=b[k]
        if v["sum"] is not None:total+=v["sum"]
    require(tot["observed"]<=MAX_ROWS,"row_limit")
    border=base+len(bins)*child
    require(base%target==0 and border%target==0,"incomplete_parent_bins")
    s=r["summary"];keys(s,SF,"summary_schema")
    for k in COUNTS:
        require(type(s[k]) is int and s[k]==tot[k],"summary_count_mismatch")
    keys(s["checks"],CF,"summary_checks_schema")
    require(all(v is True for v in s["checks"].values()),"summary_failed_check")
    require(frac(s["input_sum"])==total==frac(s["output_sum"]),"summary_sum_mismatch")
    split=target//child;parents=[]
    for i in range(0,len(bins),split):
        chunk=bins[i:i+split]; vv=[x for x in bstats[i:i+split] if x["sum"] is not None]
        c={k:sum(b[k] for b in chunk) for k in COUNTS}
        c["start"]=fmt(base+i*child);c["end"]=fmt(base+i*child+target)
        if vv:
            t=sum((x["sum"] for x in vv),Fraction())
            v={"sum":t,"min":min(x["min"] for x in vv),"max":max(x["max"] for x in vv),"mean":t/c["count"],"first":vv[0]["first"],"last":vv[-1]["last"]}
        else:v={k:None for k in STATS}
        c.update({k:out(v[k]) for k in STATS});parents.append(c)
    require(all(sum(b[k] for b in parents)==tot[k] for k in COUNTS),"conservation_failure")
    require(sum((frac(b["sum"]) for b in parents if b["sum"] is not None),Fraction())==total,"conservation_failure")
    return {"bins":parents,"source_seconds":src,"target_seconds":target,"null_policy":nullp,"missing_policy":missp,
            "summary":{**tot,"input_sum":out(total),"output_sum":out(total),"checks":{k:True for k in CF}}}
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,"duplicate_json_key");d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES,"input_limit")
        d=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Invalid("nonfinite_json")))
        print(json.dumps(rollup(d),sort_keys=True,separators=(",",":")));return 0
    except (ValueError,UnicodeError,RecursionError,OverflowError) as e:
        print(json.dumps({"error":str(e) if isinstance(e,Invalid) else "invalid_request"},sort_keys=True,separators=(",",":")));return 2
if __name__=="__main__":sys.exit(main())
