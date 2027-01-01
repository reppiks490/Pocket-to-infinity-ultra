"""AQ20 independent fixed synthetic supplied-part/profile acceptance. No original tape recovery."""
import base64,csv,hashlib,io,json,pathlib,re,subprocess,sys
from fractions import Fraction as F
from collections import Counter,defaultdict
PINS={"pinned_csvqa.py":"2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14","pinned_split_custody.py":"a2c5df1a22594ebb0f3e211d0b501093fcc56185bc2a2538ae20ce82f616b0d5","pinned_recovery_preview.py":"1fd35dace2900382d39139d51e4518086d2d253ebdefc40edca6ccec7e31f819","gap_closure.py":"b76a3b41d438eb738447a9a7cb40b39d30b6f43f9d5c510d4f254ffbc463612d","profile_evidence.py":"cc48e8d4f1a9edabb75254a82896095cf182a92d3d974c49e3d571c302f9e629"}
HEADER=["id","timestamp_us","price","volume","side"]
NUMERIC=["timestamp_us","price","volume"]
BUCKETS=("buy","sell","absent","null","unknown")
BASE=pathlib.Path(__file__).resolve().parent
def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(ok,why):
    if not ok:raise ValueError(why)
def unique(pairs):
    d={}
    for k,v in pairs:
        exact(k not in d,"duplicate_json")
        d[k]=v
    return d
def call(name,req):
    exact(name in ("gap_closure.py","profile_evidence.py"),"fixed producer")
    for f,h in PINS.items():
        exact(sha((BASE/f).read_bytes())==h,"source pin "+f)
    p=subprocess.run([sys.executable,"-B",str(BASE/name)],input=canon(req),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20)
    exact(p.returncode==0,"producer refusal "+name)
    out=json.loads(p.stdout,object_pairs_hook=unique)
    return out,sha(p.stdout)
def rows(raw):
    # Fixed, simple ASCII record mapping; no quoted cells or ambiguous side tokens.
    exact(len(raw)<=65536 and raw.endswith(b"\n"),"part bounds")
    lines=raw.decode("ascii").splitlines()
    exact(lines and lines[0]==",".join(HEADER),"part header")
    out=[]
    for n,line in enumerate(lines[1:],1):
        cols=line.split(",");exact(len(cols)==5,"row width")
        id,t,p,v,s=cols
        exact(re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}",id) and re.fullmatch(r"(?:0|-?[1-9][0-9]{0,17})",t),"identity/time")
        exact(-(2**63)<=int(t)<2**63,"timestamp")
        exact(all(re.fullmatch(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,6})?",x) for x in (p,v)) and F(v)>=0,"numeric mapping")
        exact(s in ("buy","sell","absent","null","unknown"),"side token")
        e={"id":id,"timestamp_us":int(t),"price":p,"volume":v}
        if s!="absent":e["side"]=None if s=="null" else s
        out.append((cols,e,n))
    return out
def logical(cols):
    # Independent implementation of published length-delimited row/chunk format.
    data=b"".join(len(canon(r)).to_bytes(8,"big")+canon(r) for r in cols)
    if not cols:return sha(b"")
    return sha(canon({"type":"chunk","index":1,"rows":len(cols),"sha256":sha(data)})+b"\n")
def independent_manifest(parts):
    return {"schema":"AQ03-V3-recovery-manifest-1","header":HEADER,"numeric":NUMERIC,"chunk_rows":10000,"parts":[{"ordinal":i,"bytes":len(raw),"raw_sha256":sha(raw),"logical_chunks_sha256":logical([c for c,e,n in rows(raw)])} for i,raw in enumerate(parts,1)]}
def frame(i,raw):return {"ordinal":i,"data_b64":base64.b64encode(raw).decode("ascii")}
def expected(parts,snap):
    cnt=Counter(i for i,b in snap)
    got={i:b for i,b in snap}
    return {i:"missing" if not cnt[i] else "verified" if cnt[i]==1 and got[i]==raw else "quarantined" for i,raw in enumerate(parts,1)}
def profile_base():
    return {"schema":"AQ02-V3-profile-evidence-1","synthetic_context":"AQ20-fixed-synthetic-profile","timestamp_unit":"microseconds_utc","tick_size":"0.25","tick_origin":"0.10","volume_unit":"synthetic_units","side_convention":"caller_labels_only","poc_convention":"highest_positive_volume_all_ties_lowest_tick","sessions":[{"id":"a","start_us":0,"end_us":10,"declared_event_count":3,"declared_volume":"6"},{"id":"b","start_us":10,"end_us":20,"declared_event_count":2,"declared_volume":"2"}]}
def oracle(events,report,request):
    # Independent direct exact arithmetic, bin grouping by explicit half-open bounds.
    def bucket(e):return "absent" if "side" not in e else "null" if e["side"] is None else e["side"]
    def check_group(data,g):
        v=sum((F(e["volume"]) for e in data),F(0))
        exact(g["event_count"]==len(data) and F(g["total_volume"])==v and g["event_ids"]==sorted(e["id"] for e in data),"volume/count/id oracle")
        totals={}
        for b in BUCKETS:
            z=[e for e in data if bucket(e)==b];vv=sum((F(e["volume"]) for e in z),F(0));totals[b]=vv
            exact(g["side_buckets"][b]=={"event_count":len(z),"volume":str(vv)},"side oracle")
        full=bool(data) and all(bucket(e) in ("buy","sell") for e in data)
        exact(g["complete_side_delta"]==(str(totals["buy"]-totals["sell"]) if full else None),"side delta oracle")
    check_group(events,report["all_supplied"])
    outside=list(events)
    for session,g in zip(request["sessions"],report["sessions"]):
        exact(g["id"]==session["id"],"session oracle id")
        subset=[e for e in events if session["start_us"]<=e["timestamp_us"]<session["end_us"]]
        outside=[e for e in outside if e not in subset]
        check_group(subset,g)
        levels=defaultdict(list)
        for e in subset:levels[F(e["price"])].append(e)
        exact([F(x["price"]) for x in g["levels"]]==sorted(levels),"level identity oracle")
        sums={p:sum((F(e["volume"]) for e in l),F(0)) for p,l in levels.items()}
        high=max(sums.values(),default=F(0));ties=sorted(p for p,v in sums.items() if high>0 and v==high)
        exact([F(x) for x in g["poc"]["tied_prices"]]==ties and g["poc"]["selected_price"]==(str(ties[0]) if ties else None),"POC tie oracle")
        for l in g["levels"]:check_group(levels[F(l["price"])],l)
    check_group(outside,report["out_of_session"])
    exact(report["tape_completeness"]=="unknown_supplied_rows_only" and report["input_sha256"]==sha(canon(request)),"scope/hash")
def fixture():
    h=",".join(HEADER)+"\n"
    return [(h+s).encode("ascii") for s in (
      "a0,9,0.10,2,buy\na1,0,0.1,1,null\n",
      "a2,1,0.35,3,sell\n",
      "b0,10,-0.15,2,unknown\nb1,19,-0.15,0,absent\n",
      "out1,20,0.10,4,buy\nout2,-1,0.35,3,sell\n")]
def scenarios(parts):
    p=lambda i:(i,parts[i-1])
    tamper=(2,parts[1].replace(b",3,sell",b",9,sell"))
    return [
      ("gap_closure", [p(1),tamper,p(3),p(3)], [p(2),p(1),p(3),p(3)]),
      ("complete_supplied", [p(1),p(2)], [p(4),p(3),p(2),p(1)]),
      ("loss_and_extra", [p(1),p(2),p(3),p(4)], [p(2),p(3),p(3),(99,parts[3])]),
      ("empty_supplied", [], []),
    ]
def run():
    parts=fixture();m=independent_manifest(parts);pin=sha(canon(m))
    evidence=[];calls=Counter()
    for name,before,after in scenarios(parts):
        req={"schema":"AQ03-V3-gap-closure-1","manifest":m,"manifest_sha256":pin,"before":[frame(i,b) for i,b in before],"after":[frame(i,b) for i,b in after]}
        c,ch=call("gap_closure.py",req);calls["AQ03_C"]+=1
        b,a=expected(parts,before),expected(parts,after)
        exact(c["schema"]=="AQ03-V3-C-gap-closure-receipt-1" and c["manifest_sha256"]==pin and not c["original_stream_verified"] and not c["original_stream_reconstructed"],"custody scope")
        exact(c["transitions"]==[{"ordinal":i,"before":b[i],"after":a[i]} for i in sorted(a)],"transition oracle")
        results=[]
        for label,snap,states in (("before",before,b),("after",after,a)):
            prev=c[label+"_preview"];valid=[i for i in sorted(states) if states[i]=="verified"]
            exact(prev["valid_ordinals"]==valid and prev["whole_stream_verified"] is False,"verified subset")
            by={i:r for i,r in snap};events=[];lineage=[]
            frames={f["ordinal"]:f for f in prev["frames"] if f["disposition"]=="verified"}
            exact(sorted(frames)==valid,"verified frames")
            for i in valid:
                raw=by[i];fp=frames[i];spec=m["parts"][i-1]
                exact(sha(raw)==fp["raw_sha256"]==spec["raw_sha256"] and fp["raw_bytes"]==len(raw)==spec["bytes"],"raw binding")
                parsed=rows(raw);exact(fp["logical"]["rows"]==len(parsed),"row count")
                for cols,e,n in parsed:
                    events.append(e);lineage.append({"id":e["id"],"ordinal":i,"record_ordinal":n,"raw_sha256":sha(raw),"mapped_event_sha256":sha(canon(e))})
            exact(len({e["id"] for e in events})==len(events),"duplicate event identities")
            pr={**profile_base(),"events":events};r,rh=call("profile_evidence.py",pr);calls["AQ02_C"]+=1
            oracle(events,r,pr)
            complete=len(valid)==len(parts) and len(snap)==len(parts)
            # Even full declared supplied parts cannot assert original tape or real session completeness.
            results.append({"snapshot":label,"verified_ordinals":valid,"withheld":[{"ordinal":i,"reason":states[i]} for i in sorted(states) if i not in valid],"extra_ordinals":sorted(set(i for i,_ in snap if i not in states)),"all_declared_parts_verified":complete,"mapped_lineage":lineage,"mapping_sha256":sha(canon(lineage)),"profile_input":pr,"profile_stdout_sha256":rh,"profile":r,"whole_original_session_delta":None,"whole_original_tape_verified":False,"scope":"profile of individually verified supplied rows only; incomplete supplied labels retain null delta"})
        evidence.append({"case":name,"gap_input":req,"gap_stdout_sha256":ch,"gap_receipt":c,"snapshots":results})
    return {"schema":"AQ20-V3-C-part-profile-acceptance-1","source_pins":PINS,"source_commits":{"AQ03_C":"120d745401dbee5dab414b78fcb809dfdf3d2ca0","AQ02_C":"022fd9aabe3b6b968dfcb018c8fe3c01644a8a49"},"producer_calls":dict(calls),"cases":evidence,"original_stream_recovered":False}
def main():
    try:sys.stdout.buffer.write(canon(run())+b"\n");return 0
    except (OSError,ValueError,TypeError,KeyError,RecursionError,subprocess.SubprocessError) as e:
        sys.stdout.buffer.write(canon({"error":"acceptance_failed","detail":str(e)})+b"\n");return 2
if __name__=="__main__":sys.exit(main())
