"""Exact edit-fragment continuity on synthetic source/destination clock metadata."""
import json,re,sys
from fractions import Fraction as F
MAX_BYTES=262144
TB=re.compile(r"[1-9][0-9]{0,8}/[1-9][0-9]{0,8}")
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
class Refusal(ValueError):pass
def fail(reason="invalid_request"):raise Refusal(reason)
def shape(x,fields):
    if type(x) is not dict or set(x)!=set(fields):fail()
def identity(x):
    if type(x) is not str or not ID.fullmatch(x):fail()
    return x
def tb(x):
    if type(x) is not str or not TB.fullmatch(x):fail()
    return F(x)
def ticks(x,positive=False):
    if type(x) is not int or not int(positive)<=x<=10**9:fail()
    return x
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail()
        d[k]=v
    return d
def unique_coverage(intervals):
    merged=[]
    for a,b in sorted(intervals):
        if not merged or a>merged[-1][1]:merged.append([a,b])
        else:merged[-1][1]=max(merged[-1][1],b)
    return sum((b-a for a,b in merged),0)
def audit(req):
    shape(req,("sources","edits","destination_timebase","destination_length_ticks"))
    dest_tb=tb(req["destination_timebase"]);length=ticks(req["destination_length_ticks"],True)
    ss,es=req["sources"],req["edits"]
    if type(ss) is not list or not 1<=len(ss)<=16 or type(es) is not list or not 1<=len(es)<=128:fail()
    sources={}
    for s in ss:
        shape(s,("id","timebase","length_ticks"));sid=identity(s["id"])
        if sid in sources:fail()
        sources[sid]={"timebase":tb(s["timebase"]),"length":ticks(s["length_ticks"],True),"intervals":[]}
    events={F(0):[[],[]],F(length):[[],[]]};seen=set();result=[];source_total=F(0);dest_total=F(0)
    for e in es:
        shape(e,("id","source_id","source_in","source_out","destination_start"))
        eid=identity(e["id"]);sid=identity(e["source_id"])
        if eid in seen or sid not in sources:fail()
        seen.add(eid);s=sources[sid];a,b=ticks(e["source_in"]),ticks(e["source_out"]);d=F(ticks(e["destination_start"]))
        if not a<b<=s["length"]:fail("source_interval_invalid")
        duration=(b-a)*s["timebase"];dt=duration/dest_tb;end=d+dt
        if end>length:fail("destination_out_of_bounds")
        s["intervals"].append((a,b));source_total+=duration;dest_total+=dt
        events.setdefault(d,[[],[]])[0].append(eid);events.setdefault(end,[[],[]])[1].append(eid)
        result.append({"id":eid,"source_id":sid,"source_in":a,"source_out":b,"source_duration_seconds":str(duration),"destination_start":str(d),"destination_end":str(end),"destination_duration_ticks":str(dt),"destination_end_aligned":end.denominator==1})
    points=sorted(events);active=set();regions=[];covered=F(0);gap=F(0);overlap=F(0);depth=0
    for i,p in enumerate(points[:-1]):
        adds,removes=events[p];active.difference_update(removes);active.update(adds)
        q=points[i+1];span=q-p;n=len(active);depth=max(depth,n)
        if n:covered+=span;overlap+=span*(n-1)
        else:gap+=span
        regions.append({"start":str(p),"end":str(q),"active_edit_ids":sorted(active)})
    if source_total!=dest_total*dest_tb or dest_total!=covered+overlap or F(length)!=covered+gap:raise AssertionError("conservation")
    sr=[]
    for sid,s in sources.items():
        total=sum(b-a for a,b in s["intervals"]);union=unique_coverage(s["intervals"])
        sr.append({"id":sid,"timebase":str(s["timebase"]),"length_ticks":s["length"],"source_fragment_ticks":str(total),"unique_source_ticks":str(union),"reused_source_ticks":str(total-union)})
    return {"status":"review_required" if gap or overlap or any(not x["destination_end_aligned"] for x in result) else "pass",
            "destination_timebase":str(dest_tb),"edits":result,"sources":sr,
            "destination":{"length_ticks":length,"covered_ticks":str(covered),"gap_ticks":str(gap),"overlap_excess_ticks":str(overlap),"max_depth":depth,"regions":regions},
            "conservation":{"source_duration_seconds":str(source_total),"destination_duration_ticks":str(dest_total),"destination_duration_seconds":str(dest_total*dest_tb),"duration_conserved":True,"coverage_conserved":True},
            "scope":"explicit no-speed-change half-open edit metadata only; no content or rendering"}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:fail()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail())
        print(json.dumps(audit(req),separators=(",",":")));return 0
    except Refusal as e:print(json.dumps({"error":str(e)},separators=(",",":")));return 2
    except (ValueError,TypeError,RecursionError,UnicodeError,ZeroDivisionError):print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
