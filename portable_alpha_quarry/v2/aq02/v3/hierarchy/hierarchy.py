"""AQ02 V3-B fixed three-resolution declared chart lineage, synthetic-only."""
import csv,hashlib,io,json,re,sys
from collections import Counter,defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

PINS={"aq02_pinned.py":"7bed662bf213713ad81393cc87f10bf79e31b85ab4931162e03295288d421d93",
      "aq03_pinned.py":"40fd76151d3d89ed7b2367b3504d8b8efe23baaf659f52eaf58b80729aaf6a9a",
      "aq04_pinned.py":"2368e6d979282526edcd9e55cf53445d8d3f0ba1ac62f303990356f7e0f54581"}
MAX_BYTES=8*1024*1024
MAX_EXPORTS=12
MAX_ROWS=10000
MAX_PARENT=128
IDENT=re.compile(r"[A-Za-z0-9_.:-]{1,64}")
FIELDS=("open","high","low","close","observation_count")
KINDS=("time","tick","range","heikin_ashi","brick")
class Refusal(ValueError):pass
def need(ok,code):
    if not ok:raise Refusal(code)
def serial(x):
    return [str(Fraction(v)) for v in x[0]]+[x[1]] if x is not None else None
def pins():
    for n,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest()==h,"pinned_source_mismatch")
def parse(req):
    need(isinstance(req,dict) and set(req)=={"schema","exports"} and req["schema"]=="AQ02-V3-hierarchy-1","request_schema")
    xs=req["exports"];need(isinstance(xs,list) and 1<=len(xs)<=MAX_EXPORTS,"export_limit");seen=set()
    for x in xs:
        need(isinstance(x,dict) and set(x)=={"id","context","kind","timestamp_unit","interval_seconds","window_start","window_end","csv"},"export_schema")
        for k in ("id","context"):need(isinstance(x[k],str) and IDENT.fullmatch(x[k]),"identifier")
        need(x["id"] not in seen,"duplicate_export_id");seen.add(x["id"])
        need(x["kind"] in KINDS,"chart_kind");need(x["timestamp_unit"] in ("seconds","milliseconds","iso"),"timestamp_unit")
        step=x["interval_seconds"]
        if x["kind"]=="time":need(type(step) is int and step in (1,30,300),"interval_seconds")
        else:need(step is None,"non_time_interval_forbidden")
        need(isinstance(x["csv"],str),"csv_schema")
    return xs
def audit(req):
    pins()
    import aq02_pinned as shape
    import aq03_pinned as custody
    import aq04_pinned as agg
    xs=parse(req);exports=[];slots=defaultdict(list);parents=set()
    for x in xs:
        ident,context,kind,step,unit=[x[k] for k in ("id","context","kind","interval_seconds","timestamp_unit")]
        lo,hi=[agg.instant(x[k]) for k in ("window_start","window_end")]
        need(lo<hi and hi-lo<=MAX_ROWS*300,"window_limit")
        if kind=="time":need(lo%step==hi%step==0 and (hi-lo)//step<=MAX_ROWS,"window_alignment")
        raw=x["csv"].encode("utf-8");struct=shape.audit_csv(raw,unit)
        reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True);head=next(reader);names=[shape.label(n) for n in head]
        rec=[];need(custody.custody(io.BytesIO(raw),[head[names.index(k)] for k in shape.OHLC],128,False,rec.append)==0,"custody_incomplete")
        cr=rec[-1];need(cr["logical_complete"] and cr["eof_observed"] and cr["hashed_bytes"]==len(raw) and cr["hashed_sha256"]==hashlib.sha256(raw).hexdigest(),"custody_mismatch")
        disposition="eligible_declared_time"
        if kind!="time":disposition="quarantined_declared_non_time"
        elif struct["classification"] in ("fixed_brick_candidate","ha_open_recurrence_candidate","ha_reference_consistent") or any("raw "+k in names for k in shape.OHLC):disposition="quarantined_transformed_shape"
        observed=set()
        if kind=="time":
            for ri,row in enumerate(reader,2):
                micros=shape.timestamp(row[names.index("time" if "time" in names else "timestamp")],unit,ri)
                need(micros%(step*1_000_000)==0,"timestamp_alignment");t=micros//1_000_000
                need(lo<=t<hi,"outside_declared_window");observed.add(t)
                vals=shape.row_ohlc(row,[names.index(k) for k in shape.OHLC],ri);count=None
                if "observation count" in names:
                    cell=row[names.index("observation count")].strip()
                    if cell:need(re.fullmatch(r"[0-9]{1,15}",cell),"observation_count");count=int(cell)
                if disposition=="eligible_declared_time":slots[(context,step,t)].append((vals,count,ident,ri))
            if disposition=="eligible_declared_time":
                for t in range(lo//300*300,(hi+299)//300*300,300):
                    parents.add((context,t));need(len(parents)<=MAX_PARENT,"parent_limit")
        exports.append({"id":ident,"context":context,"kind":kind,"interval_seconds":step,"timestamp_unit":unit,
                        "window_start":x["window_start"],"window_end":x["window_end"],"disposition":disposition,
                        "observed_unique":len(observed) if kind=="time" else None,"expected":(hi-lo)//step if kind=="time" else None,"structure":struct,"custody":cr})
    direct={};direct_bad=set();direct_conflicts=[];duplicates=[]
    for key,rows in sorted(slots.items()):
        c,w,t=key;values={r[0] for r in rows};counts={r[1] for r in rows if r[1] is not None}
        witnesses=[{"export_id":i,"row":j,"values":serial((v,n))} for v,n,i,j in rows]
        info={"context":c,"timestamp":agg.fmt(t),"interval_seconds":w,"witnesses":witnesses}
        if len(values)!=1 or len(counts)>1:
            direct_bad.add(key);direct_conflicts.append(info)
        else:
            n=rows[0][1] if all(r[1] is not None for r in rows) else None;direct[key]=(rows[0][0],n)
            if len(rows)>1:duplicates.append({**info,"identical":len({(r[0],r[1]) for r in rows})==1})
    def conflict(t,w,reason):return {"timestamp":agg.fmt(t),"interval_seconds":w,"reason":reason}
    def declared_constraints(v):
        return (*v[0],v[1]) if v is not None else (None,None,None,None,None)
    def combined_constraints(children):
        parts=[r["constraints_raw"] for r in children]
        hi=[v[1] for v in parts if v[1] is not None];lo=[v[2] for v in parts if v[2] is not None]
        counts=[v[4] for v in parts if v[4] is not None]
        return (parts[0][0],max(hi) if hi else None,min(lo) if lo else None,parts[-1][3],sum(counts) if counts else None)
    def partial_disagreement(v,b):
        if v is None:return []
        o,h,l,c=v[0];n=v[1]
        checks=[b[0] is not None and o!=b[0],b[1] is not None and h<b[1],b[2] is not None and l>b[2],
                b[3] is not None and c!=b[3],n is not None and b[4] is not None and n<b[4]]
        return [k for k,x in zip(FIELDS,checks) if x]
    def leaf(c,t):
        k=(c,1,t)
        if k in direct_bad:return {"status":"blocked_conflict","effective_raw":None,"fine_usable":0,"finest_supported":False,"first_conflict":conflict(t,1,"direct_disagreement"),"constraints_raw":declared_constraints(None)}
        v=direct.get(k);return {"status":"direct_only" if v else "incomplete","effective_raw":v,"fine_usable":int(v is not None),"finest_supported":v is not None,"first_conflict":None,"constraints_raw":declared_constraints(v)}
    coarsen_calls=0
    def coarsen(t,width,step,children):
        nonlocal coarsen_calls
        samples=[r["effective_raw"] for r in children]
        vals=[v for v,n in samples];nums=[n for v,n in samples]
        independent=((vals[0][0],max(v[1] for v in vals),min(v[2] for v in vals),vals[-1][3]),sum(nums) if all(n is not None for n in nums) else None)
        expected=serial(independent)
        for i,stat in enumerate(("first","max","min","last","sum")):
            request={"start":agg.fmt(t),"end":agg.fmt(t+width),"source_seconds":step,"target_seconds":width,
                    "null_policy":"skip","missing_policy":"reject","observations":[{"timestamp":agg.fmt(t+j*step),"value":s[0][i] if i<4 else s[1]} for j,s in enumerate(samples)]}
            res=agg.aggregate(request);coarsen_calls+=1
            need(all(res["summary"]["checks"].values()),"coarsening_conservation")
            got=res["bins"][0][stat]
            if i<4:need(got==expected[i],"independent_ohlc_oracle")
            elif expected[4] is not None:need(int(got)==expected[4],"independent_count_oracle")
        return independent
    def node(c,t,width,step,children):
        key=(c,width,t);direct_raw=direct.get(key);bad=key in direct_bad
        usable=sum(ch["effective_raw"] is not None for ch in children);fine=sum(ch["fine_usable"] for ch in children)
        first=next((ch["first_conflict"] for ch in children if ch["first_conflict"] is not None),None)
        missing=next((agg.fmt(t+i*step) for i,ch in enumerate(children) if ch["status"]=="incomplete"),None)
        partial=combined_constraints(children);partial_fields=partial_disagreement(direct_raw,partial)
        comp=None;effective=None;fields=[]
        if first or bad:
            status="blocked_conflict";first=first or conflict(t,width,"direct_disagreement")
        elif usable==len(children):
            comp=coarsen(t,width,step,children)
            if direct_raw is None:
                status="derived_only";effective=comp
            else:
                a,b=serial(direct_raw),serial(comp)
                fields=[FIELDS[i] for i in range(5) if a[i] is not None and b[i] is not None and a[i]!=b[i]]
                if fields:
                    status="blocked_conflict";first=conflict(t,width,"direct_aggregate_mismatch")
                elif partial_fields:
                    fields=partial_fields;status="blocked_conflict";first=conflict(t,width,"partial_direct_bound_mismatch")
                else:
                    status="corroborated";effective=(comp[0],comp[1] if a[4] is not None and b[4] is not None else None)
        elif direct_raw is not None:
            if partial_fields:
                fields=partial_fields;status="blocked_conflict";first=conflict(t,width,"partial_direct_bound_mismatch")
            else:
                status="direct_only";effective=direct_raw
        else:
            status="incomplete"
        if status=="blocked_conflict":constraints=declared_constraints(None)
        elif effective is None:constraints=partial
        else:
            constraints=declared_constraints(effective)
            if constraints[4] is None:constraints=(*constraints[:4],partial[4])
        fully=effective is not None and fine==width and all(ch["finest_supported"] for ch in children)
        return {"context":c,"timestamp":agg.fmt(t),"end":agg.fmt(t+width),"interval_seconds":width,"status":status,
                "direct_status":"conflict" if bad else "present" if direct_raw is not None else "absent",
                "direct":serial(direct_raw),"computed":serial(comp),"effective":serial(effective),
                "effective_raw":effective,"constraints_raw":constraints,
                "child_partial_constraints":{key:(str(Fraction(v)) if v is not None and i<4 else v) for i,(key,v) in enumerate(zip(("open_if_boundary_present","high_at_least","low_at_most","close_if_boundary_present","count_at_least"),partial))},
                "fine_usable":fine,"finest_supported":fully,
                "support_basis":"finest_complete" if fully else "withheld" if effective is None else "declared_direct_or_mixed",
                "count_status":"known" if effective is not None and effective[1] is not None else "unknown",
                "child_statuses":dict(sorted(Counter(ch["status"] for ch in children).items())),"child_usable":usable,
                "child_expected":len(children),"first_missing_child":missing,"first_conflict":first,"mismatched_fields":fields}
    middle=[];top=[]
    for c,t in sorted(parents):
        children=[]
        for start in range(t,t+300,30):
            n=node(c,start,30,1,[leaf(c,sec) for sec in range(start,start+30)])
            children.append(n);middle.append({k:v for k,v in n.items() if k not in ("effective_raw","constraints_raw")})
        n=node(c,t,300,30,children);top.append({k:v for k,v in n.items() if k not in ("effective_raw","constraints_raw")})
    return {"schema":"AQ02-V3-hierarchy-receipt-1","exports":exports,"middle":middle,"top":top,
            "direct_conflicts":direct_conflicts,"nonconflicting_duplicates":duplicates,
            "summary":{"parent_windows":len(top),"coarsening_calls":coarsen_calls,"quarantined_exports":sum(x["disposition"]!="eligible_declared_time" for x in exports),
                       "genuine_market_prices_verified":False,"raw_tape_reconstructed":False,"profile_ladder_verified":False,
                       "count_policy":"unknown duplicate or cross-level count not promoted; declared direct-only count remains reported",
                       "scope":"Declared synthetic context, not authenticated chart origin or source truth."},"pins":PINS}
def unique(pairs):
    obj={}
    for k,v in pairs:need(k not in obj,"duplicate_json_key");obj[k]=v
    return obj
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1);need(len(raw)<=MAX_BYTES,"input_limit")
        result=audit(json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite"))));rc=0
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,UnicodeError,OSError) as e:
        result={"error":str(e) if type(e).__name__=="Refusal" else "invalid_request"};rc=2
    print(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False));return rc
if __name__=="__main__":sys.exit(main())
