"""Fixed piecewise exact clock-epoch projection of synthetic metadata."""
import json,re,sys
from fractions import Fraction as F
from media_timing import checked,quantize,timeline,Refusal as TimingRefusal
from clock_sync import coverage
MAX_BYTES=262144
TB=re.compile(r"[1-9][0-9]{0,8}/[1-9][0-9]{0,8}")
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
class Refusal(ValueError):
    def __init__(self,reason="invalid_request",**details):
        super().__init__(reason);self.details=details
def reject(reason="invalid_request",**details):raise Refusal(reason,**details)
def keys(obj,names):
    if type(obj) is not dict or set(obj)!=set(names):reject()
def identity(x):
    if type(x) is not str or not ID.fullmatch(x):reject()
    return x
def ticks(x):
    if type(x) is not int or not -10**9<=x<=10**9:reject()
    return x
def tb(x):
    if type(x) is not str or not TB.fullmatch(x):reject()
    return F(x)
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:reject()
        d[k]=v
    return d

def make_epoch(e,nominal,clockid):
    keys(e,("id","anchors"));eid=identity(e["id"]);anchors=e["anchors"]
    if type(anchors) is not list or not 2<=len(anchors)<=16:reject()
    aa=[]
    for a in anchors:
        keys(a,("local","reference"));x,y=ticks(a["local"]),ticks(a["reference"])
        if aa and (x<=aa[-1][0] or y<=aa[-1][1]):reject("nonmonotonic_anchors",clock_id=clockid,epoch_id=eid)
        aa.append((x,y))
    x0,y0=aa[0];x1,y1=aa[-1]
    slope=checked(F(y1-y0,x1-x0));offset=checked(F(y0)-slope*x0);rr=[]
    for x,y in aa:
        modeled=checked(offset+slope*x);residual=checked(F(y)-modeled)
        if residual:reject("inconsistent_anchors",clock_id=clockid,epoch_id=eid,local=x,reference=y,predicted_ticks=str(modeled),residual_ticks=str(residual))
        rr.append({"local":x,"reference":y,"predicted_ticks":str(modeled),"residual_ticks":str(residual)})
    report={"id":eid,"local_domain":[x0,x1],"reference_domain":[y0,y1],"nominal_slope":str(nominal),"slope":str(slope),
            "offset_ticks":str(offset),"drift_ppm":str(checked((slope/nominal-1)*10**6)),"anchors":rr}
    return {"id":eid,"x0":x0,"x1":x1,"y0":y0,"y1":y1,"slope":slope,"offset":offset,"report":report,"support_local":[],"support_projected":[]}

def pieces_for(a,b,epochs,clockid,sid,ws,we,mode,rt):
    if a<epochs[0]["x0"] or b>epochs[-1]["x1"]:
        reject("unsupported_extrapolation",clock_id=clockid,segment_id=sid)
    cursor=a;pieces=[];source=0;projected=F(0);rounded=0;residual=F(0)
    for e in epochs:
        x=max(a,e["x0"]);y=min(b,e["x1"])
        if x>=y:continue
        if x!=cursor:reject("unsupported_local_gap",clock_id=clockid,segment_id=sid,unsupported_start=cursor,unsupported_end=x)
        p=checked(e["offset"]+e["slope"]*x);q=checked(e["offset"]+e["slope"]*y)
        if p<ws or q>we:reject("projected_outside_window",clock_id=clockid,segment_id=sid,epoch_id=e["id"])
        qa,qb=quantize(p,mode),quantize(q,mode)
        if not ws<=qa<=qb<=we:raise RuntimeError("rounding_inconsistency")
        exact=q-p;delta=F(qb-qa)-exact;start_error=F(qa)-p;end_error=F(qb)-q
        if exact!=(y-x)*e["slope"] or delta!=end_error-start_error:raise RuntimeError("piece_conservation")
        pieces.append({"epoch_id":e["id"],"local_start":x,"local_end":y,"source_duration_ticks":str(y-x),
                       "exact_start":str(p),"exact_end":str(q),"projected_duration_ticks":str(exact),
                       "rounded_start":qa,"rounded_end":qb,"rounded_duration_ticks":str(qb-qa),
                       "rounding_duration_residual_ticks":str(delta),"start_rounding_residual_seconds":str(checked(start_error*rt)),
                       "end_rounding_residual_seconds":str(checked(end_error*rt)),"collapsed":qa==qb})
        cursor=y;source+=y-x;projected+=exact;rounded+=qb-qa;residual+=delta
    if cursor!=b:reject("unsupported_local_gap",clock_id=clockid,segment_id=sid,unsupported_start=cursor,unsupported_end=b)
    if source!=b-a or F(rounded)-projected!=residual:raise RuntimeError("segment_conservation")
    return {"id":sid,"source_start":a,"source_end":b,"source_duration_ticks":str(source),"projected_duration_ticks":str(projected),
            "rounded_duration_ticks":str(rounded),"rounding_duration_residual_ticks":str(residual),
            "source_partition_conserved":True,"projected_and_rounding_conserved":True,"pieces":pieces}

def run(req):
    keys(req,("reference_timebase","window_start","window_end","rounding","clocks"))
    rt=tb(req["reference_timebase"]);ws=ticks(req["window_start"]);we=ticks(req["window_end"]);mode=req["rounding"]
    if ws>=we or mode not in ("floor","ceil","nearest_even"):reject()
    clocks=req["clocks"]
    if type(clocks) is not list or not 1<=len(clocks)<=8:reject()
    ids=[];result=[];exact=[];rounded=[];segment_count=epoch_count=piece_count=0
    for clock in clocks:
        keys(clock,("id","timebase","epochs","segments"))
        cid=identity(clock["id"]);lt=tb(clock["timebase"]);ee=clock["epochs"];ss=clock["segments"]
        if cid in ids or type(ee) is not list or not 1<=len(ee)<=16 or type(ss) is not list:reject()
        ids.append(cid);epoch_count+=len(ee);segment_count+=len(ss)
        if epoch_count>32:reject("epoch_limit")
        if segment_count>128:reject("segment_limit")
        nominal=checked(lt/rt);epochs=[];eids=set()
        for e in ee:
            new=make_epoch(e,nominal,cid)
            if new["id"] in eids:reject("duplicate_epoch_id",clock_id=cid)
            eids.add(new["id"])
            if epochs:
                prev=epochs[-1]
                if new["x0"]<prev["x1"]:reject("overlapping_local_epochs",clock_id=cid,epoch_id=new["id"])
                if new["y0"]<prev["y1"]:reject("overlapping_reference_epochs",clock_id=cid,epoch_id=new["id"])
                if new["x0"]==prev["x1"] and new["y0"]!=prev["y1"]:reject("shared_boundary_inconsistent",clock_id=cid,epoch_id=new["id"])
                new["report"]["prior_local_gap_ticks"]=new["x0"]-prev["x1"]
                new["report"]["prior_reference_gap_ticks"]=new["y0"]-prev["y1"]
            else:
                new["report"]["prior_local_gap_ticks"]=None;new["report"]["prior_reference_gap_ticks"]=None
            epochs.append(new)
        sr=[];sids=set();local=[];projected=F(0);rounded_total=F(0);rounding_delta=F(0);epochmap={e["id"]:e for e in epochs}
        for s in ss:
            keys(s,("id","start","end"));sid=identity(s["id"]);a=ticks(s["start"]);b=ticks(s["end"])
            if sid in sids or not a<b:reject("invalid_segment")
            sids.add(sid);local.append((F(a),F(b)))
            item=pieces_for(a,b,epochs,cid,sid,ws,we,mode,rt);sr.append(item)
            piece_count+=len(item["pieces"])
            if piece_count>256:reject("piece_limit")
            projected+=F(item["projected_duration_ticks"]);rounded_total+=F(item["rounded_duration_ticks"]);rounding_delta+=F(item["rounding_duration_residual_ticks"])
            for p in item["pieces"]:
                pid=sid+"@"+p["epoch_id"]
                epoch=epochmap[p["epoch_id"]]
                epoch["support_local"].append((F(p["local_start"]),F(p["local_end"])))
                epoch["support_projected"].append((F(p["exact_start"]),F(p["exact_end"])))
                exact.append((cid,pid,F(p["exact_start"]),F(p["exact_end"])))
                if not p["collapsed"]:rounded.append((cid,pid,F(p["rounded_start"]),F(p["rounded_end"])))
        audit=timeline(local);source_total=sum((b-a for a,b in local),F(0));source_union=F(audit["union_covered"])
        if source_total!=source_union+F(audit["overlap_excess"]) or rounded_total-projected!=rounding_delta:raise RuntimeError("clock_conservation")
        epoch_source_union=F(0);epoch_projected_union=F(0);epoch_source_total=F(0);epoch_projected_total=F(0)
        for e in epochs:
            la,pa=e["support_local"],e["support_projected"]
            ls,ps=timeline(la),timeline(pa)
            lu,pu=F(ls["union_covered"]),F(ps["union_covered"])
            lo,po=F(ls["overlap_excess"]),F(ps["overlap_excess"])
            ltotal=sum((b-a for a,b in la),F(0));ptotal=sum((b-a for a,b in pa),F(0))
            if lu+lo!=ltotal or pu+po!=ptotal or pu!=lu*e["slope"] or po!=lo*e["slope"] or ptotal!=ltotal*e["slope"]:
                raise RuntimeError("epoch_support_conservation")
            epoch_source_union+=lu;epoch_projected_union+=pu;epoch_source_total+=ltotal;epoch_projected_total+=ptotal
            e["report"]["support"]={"source_union_ticks":str(lu),"source_interval_total_ticks":str(ltotal),"source_overlap_excess_ticks":str(lo),
                                    "projected_union_ticks":str(pu),"projected_interval_total_ticks":str(ptotal),
                                    "projected_overlap_excess_ticks":str(po),"conserved":True}
        if epoch_source_union!=source_union or epoch_source_total!=source_total or epoch_projected_total!=projected:
            raise RuntimeError("epoch_support_conservation")
        result.append({"id":cid,"local_timebase_seconds_per_tick":str(lt),"epochs":[e["report"] for e in epochs],"segments":sr,
                       "source_support":{"union_ticks":str(source_union),"interval_total_ticks":str(source_total),
                                         "overlap_excess_ticks":audit["overlap_excess"],"nominal_interval_seconds":str(checked(source_total*lt))},
                       "projected_union_ticks":str(epoch_projected_union),"projected_interval_total_ticks":str(projected),"projected_interval_seconds":str(checked(projected*rt)),
                       "rounded_interval_total_ticks":str(rounded_total),"rounding_duration_residual_ticks":str(rounding_delta)})
    ec=coverage(exact,ids,ws,we);rc=coverage(rounded,ids,ws,we)
    for c,e,r in zip(result,ec["per_clock"],rc["per_clock"]):
        if F(c["projected_union_ticks"])!=F(e["covered_ticks"]) or F(c["projected_interval_total_ticks"])!=F(e["interval_total_ticks"]) or F(c["rounded_interval_total_ticks"])!=F(r["interval_total_ticks"]):
            raise RuntimeError("coverage_conservation")
    return {"schema":"aq17.piecewise-clock.v1","reference_timebase_seconds_per_tick":str(rt),"window_start":ws,"window_end":we,"rounding":mode,
            "epoch_count":epoch_count,"segment_count":segment_count,"piece_count":piece_count,"clocks":result,"exact_coverage":ec,"rounded_coverage":rc,
            "coverage_change_ticks":str(F(rc["covered_ticks"])-F(ec["covered_ticks"])),
            "scope":"synthetic declared piecewise affine metadata only; no extrapolation, samples, content or resampling"}

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:reject("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:reject())
        print(json.dumps(run(req),ensure_ascii=True,sort_keys=True,separators=(",",":")));return 0
    except Refusal as e:
        print(json.dumps({"error":str(e),**e.details},sort_keys=True,separators=(",",":")));return 2
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError,TimingRefusal):
        print('{"error":"invalid_request"}');return 2
    except RuntimeError:
        print('{"error":"internal_inconsistency"}');return 3
if __name__=="__main__":sys.exit(main())
