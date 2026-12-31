"""AQ18 fixed selected-field constant-exceedance episode receipt projection."""
import json,sys,re,datetime as dt
from fractions import Fraction as F
MAX=1024*1024
CAP=512
MAX_WIDTH=366*86400
TOP="bins checks disagreement_receipt_sha256 episodes minimum_duration_seconds paired_receipt_sha256 rollup schema scope summary target_seconds tolerance_exact unit value_semantics".split()
STATS="above_seconds absolute_integral below_seconds common_seconds equal_seconds left_only_seconds neither_seconds nonqualifying_above_seconds qualifying_above_seconds right_only_seconds".split()
COUNTS=[k for k in STATS if k!="absolute_integral"]
SCOPE="Strict absolute discrepancy > tolerance on known common constant support only. Whole in-window episode qualifies at inclusive minimum duration, clipped per bin without requalification. Equality and unknown gaps break runs, no observations inferred beyond declared support/window and no prediction or alert action."
EPOCH=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
def need(ok,e):
    if not ok:raise ValueError(e)
def shape(o,keys,e):need(isinstance(o,dict) and set(o)==set(keys),e)
def num(v,lo,hi,e):need(type(v) is int and lo<=v<=hi,e);return v
def rat(s):
    need(isinstance(s,str) and len(s)<=512 and re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?",s) is not None,"rational_invalid")
    v=F(s);need(str(v)==s,"rational_noncanonical");return v
def instant(s):
    need(isinstance(s,str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",s) is not None,"timestamp_invalid")
    try:d=dt.datetime.strptime(s,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:raise ValueError("timestamp_invalid")
    z=d-EPOCH;return z.days*86400+z.seconds
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate_json_key");d[k]=v
    return d
def invalid(_):raise ValueError("invalid_request")
def integer(s):
    need(len(s.lstrip("-"))<=16 and abs(int(s))<=9007199254740991,"invalid_request");return int(s)
def depth(v,n=0):
    need(n<=32,"invalid_request")
    if isinstance(v,str):need(not any(0xD800<=ord(x)<=0xDFFF for x in v),"invalid_request")
    elif isinstance(v,list):
        for x in v:depth(x,n+1)
    elif isinstance(v,dict):
        for k,x in v.items():depth(k,n+1);depth(x,n+1)
def stats(o,width,tol):
    v={k:num(o[k],0,width,"duration_invalid") for k in COUNTS};ab=rat(o["absolute_integral"]);v["absolute_integral"]=ab
    c,lo,eq,hi=[v[k] for k in ("common_seconds","below_seconds","equal_seconds","above_seconds")]
    need(lo+eq+hi==c and c+v["left_only_seconds"]+v["right_only_seconds"]+v["neither_seconds"]==width and v["qualifying_above_seconds"]+v["nonqualifying_above_seconds"]==hi,"partition_mismatch")
    need(ab>=0 and (tol>0 or lo==0),"absolute_integral_mismatch")
    lower=tol*(eq+hi)
    need(ab>lower if hi else ab>=lower and (ab<tol*(eq+lo) if lo else ab==lower),"absolute_integral_mismatch")
    return v
def sum_stats(rows):return {k:sum((x[k] for x in rows),F(0) if k=="absolute_integral" else 0) for k in STATS}
def frac(n,d):return str(F(n,d)) if d else None
def project(o):
    shape(o,TOP,"receipt_schema");need(o["schema"]=="aq04.constant-exceedance-episodes.v1" and o["value_semantics"]=="constant","receipt_schema")
    need(o["scope"]==SCOPE,"scope_invalid");unit=o["unit"];need(isinstance(unit,str) and re.fullmatch(r"[A-Za-z0-9_./%*^ -]{1,48}",unit) is not None,"unit_invalid")
    for k in ("disagreement_receipt_sha256","paired_receipt_sha256"):need(isinstance(o[k],str) and re.fullmatch("[0-9a-f]{64}",o[k]) is not None,"digest_invalid")
    w=num(o["target_seconds"],1,MAX_WIDTH,"resolution_invalid");minimum=num(o["minimum_duration_seconds"],1,MAX_WIDTH,"duration_threshold_invalid");tol=rat(o["tolerance_exact"]);need(tol>=0,"tolerance_negative")
    B=o["bins"];need(isinstance(B,list) and 1<=len(B)<=CAP,"bin_limit");a=None;values=[]
    for i,x in enumerate(B):
        shape(x,STATS+["start","end"],"bin_schema");s,e=instant(x["start"]),instant(x["end"])
        if a is None:a=s
        need(a%w==0 and s==a+i*w and e==s+w,"grid_invalid");values.append(stats(x,w,tol))
    end=a+len(B)*w;window=end-a;episodes=o["episodes"];need(isinstance(episodes,list) and len(episodes)<=4000,"episode_limit")
    clipped=[[0,0] for _ in B];last=None;durations=[];qualcount=0
    for x in episodes:
        shape(x,("start","end","duration_seconds","qualifies"),"episode_schema");s,e=instant(x["start"]),instant(x["end"])
        need(a<=s<e<=end,"episode_range");need(last is None or s>last,"episode_separation")
        n=num(x["duration_seconds"],1,window,"episode_duration");need(n==e-s,"episode_duration")
        qual=n>=minimum;need(x["qualifies"] is qual,"episode_qualification");durations.append(n);qualcount+=int(qual);last=e
        while s<e:
            i=(s-a)//w;z=min(e,a+(i+1)*w);clipped[i][0]+=z-s;clipped[i][1]+=(z-s) if qual else 0;s=z
    for row,(above,qual) in zip(values,clipped):need(row["above_seconds"]==above and row["qualifying_above_seconds"]==qual,"episode_clipping_mismatch")
    total=sum_stats(values);summary=o["summary"];shape(summary,STATS+["episode_count","qualifying_episode_count","longest_episode_seconds"],"summary_schema")
    need(stats(summary,window,tol)==total and all(type(summary[k]) is int and summary[k]==v for k,v in (("episode_count",len(episodes)),("qualifying_episode_count",qualcount),("longest_episode_seconds",max(durations,default=0)))),"summary_mismatch")
    roll=o["rollup"];checks=["above_episodes_conserved","absolute_integrals_exact","episode_separation","known_support_exact","per_bin_partition_conserved","qualified_duration_conserved","upstream_checks_true"]
    if roll is not None:
        checks.append("rollup_conserved");shape(roll,("target_seconds","bins"),"rollup_schema");W=num(roll["target_seconds"],1,MAX_WIDTH,"rollup_grid");need(W>w and W%w==0 and a%W==0 and window%W==0,"rollup_grid")
        f=W//w;rb=roll["bins"];need(isinstance(rb,list) and len(rb)==len(B)//f,"rollup_grid")
        for i,x in enumerate(rb):
            shape(x,STATS+["start","end"],"rollup_schema");need(instant(x["start"])==a+i*W and instant(x["end"])==a+(i+1)*W,"rollup_grid")
            need(stats(x,W,tol)==sum_stats(values[i*f:(i+1)*f]),"rollup_mismatch")
    shape(o["checks"],checks,"checks_invalid");need(all(v is True for v in o["checks"].values()),"checks_invalid")
    return {"schema":"aq18.episode-projection.v1","unit":unit,"window_seconds":window,"common_fraction_of_window_exact":frac(total["common_seconds"],window),"above_fraction_of_common_exact":frac(total["above_seconds"],total["common_seconds"]),
      "qualifying_fraction_of_above_exact":frac(total["qualifying_above_seconds"],total["above_seconds"]),"qualifying_fraction_of_window_exact":frac(total["qualifying_above_seconds"],window),"bins":[{"start":x["start"],"end":x["end"],"qualifying_fraction_of_bin_exact":frac(v["qualifying_above_seconds"],w)} for x,v in zip(B,values)],
      "scope":"Selected receipt consistency only; non-touching episodes and aggregate duration/absolute-integral constraints verified, but gap/equality positions and raw observations not recoverable. Fractions are descriptive known support durations, not probabilities or alert actions."}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX+1);need(len(raw)<=MAX,"input_limit")
        p=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_int=integer,parse_float=invalid,parse_constant=invalid);depth(p);r=project(p);rc=0
    except ValueError as e:r={"error":str(e) if type(e) is ValueError else "invalid_request"};rc=2
    except (TypeError,UnicodeError,RecursionError,ArithmeticError):r={"error":"invalid_request"};rc=2
    print(json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=True));return rc
if __name__=="__main__":sys.exit(main())
