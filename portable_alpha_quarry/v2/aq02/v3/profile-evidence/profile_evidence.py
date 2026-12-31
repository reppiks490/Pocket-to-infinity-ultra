"""AQ02 V3-C exact supplied synthetic event profile evidence only."""
import bisect,hashlib,json,re,sys
from fractions import Fraction as F
MAX_BYTES=1048576
MAX_EVENTS=10000
MAX_LEVELS=4096
IDENT=re.compile(r"[A-Za-z0-9_.:-]{1,64}")
DECIMAL=re.compile(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,6})?")
BUCKETS=("buy","sell","absent","null","unknown")
class Refusal(ValueError):
    def __init__(self,reason="invalid_request",**details):
        super().__init__(reason);self.details=details
def reject(reason="invalid_request",**details):raise Refusal(reason,**details)
def keys(obj,names):
    if type(obj) is not dict or set(obj)!=set(names):reject()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:reject()
        d[k]=v
    return d
def identity(x):
    if type(x) is not str or not IDENT.fullmatch(x):reject()
    return x
def integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:reject()
    return x
def timestamp(x):
    return integer(x,-(2**63),2**63-1)
def decimal(x,nonnegative=False):
    if type(x) is not str or not DECIMAL.fullmatch(x):reject("decimal")
    value=F(x)
    if nonnegative and value<0:reject("negative_volume")
    return value
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def sha(x):
    return hashlib.sha256(canonical(x).encode("ascii")).hexdigest()

def empty():
    return {"count":0,"volume":F(0),"buckets":{k:[0,F(0)] for k in BUCKETS},"ids":[]}
def add(g,id,v,side):
    g["count"]+=1;g["volume"]+=v;g["ids"].append(id)
    b=g["buckets"][side];b[0]+=1;b[1]+=v
def side_bucket(event):
    if "side" not in event:return "absent"
    if event["side"] is None:return "null"
    if type(event["side"]) is str and event["side"] in ("buy","sell","unknown"):return event["side"]
    reject("side_classification")
def summarize(g):
    b=g["buckets"];n=g["count"];v=g["volume"]
    if sum(x[0] for x in b.values())!=n or sum((x[1] for x in b.values()),F(0))!=v:raise RuntimeError("side_conservation")
    labeled=b["buy"][0]+b["sell"][0];classified=b["buy"][1]+b["sell"][1];net=b["buy"][1]-b["sell"][1]
    full=n>0 and labeled==n
    return {"event_count":n,"total_volume":str(v),"event_ids":sorted(g["ids"]),
            "side_buckets":{k:{"event_count":v[0],"volume":str(v[1])} for k,v in b.items()},
            "classified_volume":str(classified),"unclassified_volume":str(v-classified),
            "classified_net_volume":str(net),"complete_event_side_labels":full,
            "complete_volume_side_assignment":n>0 and classified==v,
            "complete_side_delta":str(net) if full else None,
            "side_evidence_status":"empty_supplied" if not n else "all_supplied_event_labels_classified" if full else "incomplete_supplied_event_classification",
            "bid_ask_status":"not_supplied_not_inferred"}

def run(req):
    keys(req,("schema","synthetic_context","timestamp_unit","tick_size","tick_origin","volume_unit","side_convention","poc_convention","sessions","events"))
    if req["schema"]!="AQ02-V3-profile-evidence-1" or req["timestamp_unit"]!="microseconds_utc" or req["side_convention"]!="caller_labels_only" or req["poc_convention"]!="highest_positive_volume_all_ties_lowest_tick":reject("convention")
    context=identity(req["synthetic_context"]);unit=identity(req["volume_unit"])
    tick=decimal(req["tick_size"]);origin=decimal(req["tick_origin"])
    if tick<=0:reject("nonpositive_tick")
    ss,ee=req["sessions"],req["events"]
    if type(ss) is not list or not 1<=len(ss)<=32 or type(ee) is not list or len(ee)>MAX_EVENTS:reject("session_or_event_limit")
    sessions=[];seen=set()
    for s in ss:
        keys(s,("id","start_us","end_us","declared_event_count","declared_volume"))
        sid=identity(s["id"]);lo=timestamp(s["start_us"]);hi=timestamp(s["end_us"])
        if sid in seen or lo>=hi:reject("session_identity_or_bounds")
        seen.add(sid)
        count=s["declared_event_count"];vol=s["declared_volume"]
        if count is not None:integer(count,0,MAX_EVENTS)
        if vol is not None:vol=decimal(vol,True)
        sessions.append({"id":sid,"start":lo,"end":hi,"declared_count":count,"declared_volume":vol,"data":empty(),"levels":{}})
    sessions.sort(key=lambda s:(s["start"],s["id"]))
    for a,b in zip(sessions,sessions[1:]):
        if b["start"]<a["end"]:reject("overlapping_sessions",first=a["id"],second=b["id"])
    starts=[s["start"] for s in sessions];all_events=empty();outside=empty();outside_rows=[];ids=set();level_count=0
    for i,e in enumerate(ee):
        if type(e) is not dict or set(e) not in ({"id","timestamp_us","price","volume"},{"id","timestamp_us","price","volume","side"}):reject("event_schema",ordinal=i)
        eid=identity(e["id"])
        if eid in ids:reject("duplicate_event_id",event_id=eid)
        ids.add(eid);t=timestamp(e["timestamp_us"]);price=decimal(e["price"]);vol=decimal(e["volume"],True)
        q=(price-origin)/tick
        if q.denominator!=1 or abs(q)>10**12:reject("off_grid_or_tick_index_limit",event_id=eid)
        k=int(q);side=side_bucket(e);add(all_events,eid,vol,side)
        j=bisect.bisect_right(starts,t)-1
        if j<0 or t>=sessions[j]["end"]:
            add(outside,eid,vol,side)
            outside_rows.append({"id":eid,"timestamp_us":t,"tick_index":k,"price":str(price),"volume":str(vol),"side_status":side})
            continue
        s=sessions[j];add(s["data"],eid,vol,side)
        if k not in s["levels"]:
            level_count+=1
            if level_count>MAX_LEVELS:reject("price_level_limit")
            s["levels"][k]=empty()
        add(s["levels"][k],eid,vol,side)
    result=[];assigned_count=0;assigned_volume=F(0)
    for s in sessions:
        g=s["data"];a=summarize(g);levels=[]
        for k,vg in sorted(s["levels"].items()):
            levels.append({"tick_index":k,"price":str(origin+k*tick),**summarize(vg)})
        if sum(z["count"] for z in s["levels"].values())!=g["count"] or sum((z["volume"] for z in s["levels"].values()),F(0))!=g["volume"]:raise RuntimeError("level_conservation")
        for k in BUCKETS:
            if sum(z["buckets"][k][0] for z in s["levels"].values())!=g["buckets"][k][0] or sum((z["buckets"][k][1] for z in s["levels"].values()),F(0))!=g["buckets"][k][1]:raise RuntimeError("level_side_conservation")
        maximum=max((z["volume"] for z in s["levels"].values()),default=F(0))
        tied=sorted(k for k,z in s["levels"].items() if maximum>0 and z["volume"]==maximum)
        poc={"selected_tick_index":tied[0] if tied else None,"selected_price":str(origin+tied[0]*tick) if tied else None,
             "tied_tick_indices":tied,"tied_prices":[str(origin+k*tick) for k in tied],"max_volume":str(maximum) if tied else None,
             "status":"selected_by_explicit_lowest_tick_tie_convention" if tied else "undefined_no_positive_supplied_volume"}
        dc,dv=s["declared_count"],s["declared_volume"]
        cd=g["count"]-dc if dc is not None else None;vd=g["volume"]-dv if dv is not None else None
        control_status="mismatch" if (cd is not None and cd!=0) or (vd is not None and vd!=0) else "match" if dc is not None and dv is not None else "partial_match" if dc is not None or dv is not None else "not_declared"
        assigned_volume+=g["volume"];assigned_count+=g["count"]
        result.append({"id":s["id"],"start_us":s["start"],"end_us":s["end"],**a,"levels":levels,"poc":poc,
                       "profile_status":"empty_supplied" if not g["count"] else "positive_supplied_volume" if g["volume"]>0 else "zero_volume_only",
                       "declared_event_count":dc,"declared_volume":str(dv) if dv is not None else None,
                       "declared_count_delta":cd,"declared_volume_delta":str(vd) if vd is not None else None,
                       "control_status":control_status,"level_conserved":True})
    if assigned_count+outside["count"]!=all_events["count"] or assigned_volume+outside["volume"]!=all_events["volume"]:raise RuntimeError("session_conservation")
    for b in BUCKETS:
        if sum(s["data"]["buckets"][b][0] for s in sessions)+outside["buckets"][b][0]!=all_events["buckets"][b][0] or sum((s["data"]["buckets"][b][1] for s in sessions),F(0))+outside["buckets"][b][1]!=all_events["buckets"][b][1]:raise RuntimeError("session_side_conservation")
    return {"schema":"AQ02-V3-profile-evidence-report-1","synthetic_context":context,"input_sha256":sha(req),
            "timestamp_unit":req["timestamp_unit"],"tick_size":str(tick),"tick_origin":str(origin),"volume_unit":unit,
            "side_convention":req["side_convention"],"poc_convention":req["poc_convention"],"sessions":result,
            "out_of_session":{**summarize(outside),"events":sorted(outside_rows,key=lambda e:e["id"]),"disposition":"excluded_from_declared_sessions"},
            "all_supplied":summarize(all_events),
            "conservation":{"input_event_count":all_events["count"],"assigned_event_count":assigned_count,"outside_event_count":outside["count"],
                            "input_volume":str(all_events["volume"]),"assigned_volume":str(assigned_volume),"outside_volume":str(outside["volume"]),
                            "count_conserved":True,"volume_conserved":True,"side_buckets_conserved":True},
            "tape_completeness":"unknown_supplied_rows_only","scope":"synthetic explicit price-volume evidence; no OHLC reconstruction, bid-ask inference or vendor footprint"}

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:reject("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:reject())
        print(canonical(run(req)));return 0
    except Refusal as e:
        print(canonical({"error":str(e),**e.details}));return 2
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError):
        print('{"error":"invalid_request"}');return 2
    except RuntimeError:
        print('{"error":"internal_inconsistency"}');return 3
if __name__=="__main__":sys.exit(main())
