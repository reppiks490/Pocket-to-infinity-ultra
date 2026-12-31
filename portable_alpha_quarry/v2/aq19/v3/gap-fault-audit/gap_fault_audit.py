"""AQ19 V3-C independent fixed two-snapshot gap closure fault/resource audit."""
import argparse,base64,hashlib,json,os,pathlib,platform,statistics,subprocess,sys
PINS={"gap_closure.py":"b76a3b41d438eb738447a9a7cb40b39d30b6f43f9d5c510d4f254ffbc463612d",
      "pinned_recovery_preview.py":"1fd35dace2900382d39139d51e4518086d2d253ebdefc40edca6ccec7e31f819",
      "pinned_split_custody.py":"a2c5df1a22594ebb0f3e211d0b501093fcc56185bc2a2538ae20ce82f616b0d5",
      "pinned_csvqa.py":"2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"}
SRC_COMMIT="120d745401dbee5dab414b78fcb809dfdf3d2ca0"
FIELDS=("rows","width_mismatch","numeric_cells","missing","nonfinite","invalid_numeric","parse_anomalies","encoding_anomalies","limit_anomalies","parts","bytes")
CHUNK=2048
MAX_INPUT=4*1024*1024
MAX_OUTPUT=1024*1024
AS=128*1024*1024
CPU=10
WALL=15
def compact(o):return json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")
def line(o):return compact(o)+b"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def part(n,i):
    # Independent synthetic lexical CSV + record-digest generator, no scanner calls.
    rows=[];raw=[b"id,value\n"];tot={k:0 for k in FIELDS};logical=hashlib.sha256()
    for j in range(n):
        ident=str(i*n+j);kind=j%5
        row=[ident,str(-3*(i*n+j)-7)] if kind==0 else [ident,""] if kind==1 else [ident,"NaN"] if kind==2 else [ident,"bad"] if kind==3 else [ident]
        raw.append((",".join(row)+"\n").encode("ascii"));rows.append(row);tot["rows"]+=1
        if kind==4:tot["width_mismatch"]+=1
        else:
            tot["numeric_cells"]+=1
            if kind:tot[{1:"missing",2:"nonfinite",3:"invalid_numeric"}[kind]]+=1
    for start in range(0,n,CHUNK):
        chunk=rows[start:start+CHUNK];dig=hashlib.sha256()
        for row in chunk:
            value=json.dumps(row,ensure_ascii=True,separators=(",",":")).encode("ascii")
            dig.update(len(value).to_bytes(8,"big"));dig.update(value)
        logical.update(line({"type":"chunk","index":start//CHUNK+1,"rows":len(chunk),"sha256":dig.hexdigest()}))
    data=b"".join(raw);tot.update(parts=1,bytes=len(data))
    return data,logical.hexdigest(),tot
def manifest(parts):
    return {"schema":"AQ03-V3-recovery-manifest-1","header":["id","value"],"numeric":["value"],"chunk_rows":CHUNK,
            "parts":[{"ordinal":i,"bytes":len(p[0]),"raw_sha256":sha(p[0]),"logical_chunks_sha256":p[1]} for i,p in enumerate(parts,1)]}
def frame(i,raw):return {"ordinal":i,"data_b64":base64.b64encode(raw).decode("ascii")}
def request(m,b,a,pin=None):
    return {"schema":"AQ03-V3-gap-closure-1","manifest":m,"manifest_sha256":sha(compact(m)) if pin is None else pin,"before":b,"after":a}
def totals(parts,ids):
    t={k:0 for k in FIELDS}
    for i in ids:
        for k in t:t[k]+=parts[i-1][2][k]
    return t
def truth(parts,snapshot,m):
    # Compare supplied explicit bytes with independent expected fixture records.
    # A duplicate expected ordinal quarantines all its copies; extras separate.
    supplied={}
    for f in snapshot:supplied.setdefault(f["ordinal"],[]).append(base64.b64decode(f["data_b64"],validate=True))
    valid=[];missing=[];quarantine=[]
    for i,p in enumerate(parts,1):
        copies=supplied.get(i,[]);spec=m["parts"][i-1]
        if not copies:missing.append(i)
        elif len(copies)!=1 or copies[0]!=p[0] or spec["raw_sha256"]!=sha(p[0]) or spec["logical_chunks_sha256"]!=p[1] or spec["bytes"]!=len(p[0]):quarantine.append(i)
        else:valid.append(i)
    return {"valid":valid,"missing":missing,"quarantine":quarantine,"extra":sorted(set(supplied)-set(range(1,len(parts)+1))),"totals":totals(parts,valid)}
def fixtures(n):
    parts=[part(n,i) for i in range(3)];m=manifest(parts);f=[frame(i,p[0]) for i,p in enumerate(parts,1)]
    mut=frame(2,parts[1][0][:-1]+b" ")
    if mut==f[1]:raise ValueError("fixture_mutation")
    out=[]
    def add(name,b,a,manifest_=m,pin=None,error=None,detail=None):
        req=request(manifest_,b,a,pin);wire=compact(req)
        e={"error":error,"detail":detail}
        if error is None:
            before=truth(parts,b,manifest_);after=truth(parts,a,manifest_)
            bv,av=set(before["valid"]),set(after["valid"]);ret=sorted(bv&av);gain=sorted(av-bv);lost=sorted(bv-av)
            strict=after["valid"]==[1,2,3] and not after["extra"] and not after["quarantine"]
            def state(t,i):return "verified" if i in t["valid"] else "missing" if i in t["missing"] else "quarantined"
            e.update(before=before,after=after,retained=ret,gained=gain,lost=lost,strict=strict,
               coverage="mixed_change" if lost and gain else "regressed" if lost else "coverage_increased_without_loss" if gain else "unchanged",
               transitions=[{"ordinal":i,"before":state(before,i),"after":state(after,i)} for i in range(1,4)],
               missing_to_verified=[i for i in gain if i in before["missing"]],quarantine_to_verified=[i for i in gain if i in before["quarantine"]],
               conserved={"verified_retained":totals(parts,ret),"verified_gained":totals(parts,gain),"verified_lost":totals(parts,lost),
                          "before":before["totals"],"after":after["totals"],"delta":{k:after["totals"][k]-before["totals"][k] for k in FIELDS},"exact":True})
            if strict:
                am={"schema":"AQ03-V3-parts-1","header":manifest_["header"],"numeric":manifest_["numeric"],"chunk_rows":manifest_["chunk_rows"],
                    "parts":[{"ordinal":i,"bytes":len(p[0]),"sha256":sha(p[0])} for i,p in enumerate(parts,1)]}
                e["temporary_sha"]=sha(line(am)+b"".join(line({"ordinal":i,"bytes":len(p[0])})+p[0] for i,p in enumerate(parts,1)))
        out.append((name,wire,e,req,parts))
    add("complete_gain",[f[2]],[f[2],f[0],f[1]])
    add("mixed_change",f[:2],f[1:])
    add("regressed",f,f[:1])
    add("complete_unchanged",[f[1],f[2],f[0]],[f[2],f[0],f[1]])
    add("duplicate_repaired",[f[0],f[0],f[1]],f)
    add("duplicate_after",f,[f[0],f[1],f[1],f[2]])
    add("tamper_after",f[1:],[f[0],mut,f[2]])
    add("tamper_repaired",[f[0],mut,f[2]],f)
    add("extra_after",f[:1],f+[frame(7,b"extra\n")])
    mm=json.loads(compact(m));mm["parts"][1]["logical_chunks_sha256"]="0"*64
    add("stale_manifest",f,f,mm,sha(compact(m)),error="preview_refused",detail={"snapshot":"before","reason":"manifest_pin_mismatch"})
    add("logical_pin_mismatch",f,f,mm)
    add("late_invalid_base64",f[:1],[f[0],{"ordinal":2,"data_b64":"!!!"}],error="frame_base64")
    add("too_many_frames",[],[frame(1,b"x")]*257,error="snapshot_frame_count")
    add("empty_both",[],[])
    add("empty_frame",f[:1],[f[0],{"ordinal":2,"data_b64":""}],error="frame_empty")
    return out

def sources():
    env=os.environ.get("AQ19C_CANDIDATE_SOURCE")
    if env is not None:
        raw=json.loads(env)
        if type(raw) is not dict or set(raw)!=set(PINS) or any(type(raw[k]) is not str or sha(raw[k].encode())!=v for k,v in PINS.items()):
            raise ValueError("candidate_source_pin")
        return "in_memory_exact_source_virtual_readonly_adjacent_pins",None,env
    root=pathlib.Path(__file__).resolve().parent/"candidate"
    for k,v in PINS.items():
        with (root/k).open("rb") as f:b=f.read(32769)
        if len(b)>32768 or sha(b)!=v:raise ValueError("candidate_source_pin")
    return "physical_adjacent_pins",str(root),None
# Fixed child boot: only exact pinned source bytes and literal candidate
# entrypoint, no user path/code selector or arbitrary dispatch.
BOOT= r"""
import os,sys,json,io,pathlib,hashlib
pins={"gap_closure.py":"b76a3b41d438eb738447a9a7cb40b39d30b6f43f9d5c510d4f254ffbc463612d","pinned_recovery_preview.py":"1fd35dace2900382d39139d51e4518086d2d253ebdefc40edca6ccec7e31f819","pinned_split_custody.py":"a2c5df1a22594ebb0f3e211d0b501093fcc56185bc2a2538ae20ce82f616b0d5","pinned_csvqa.py":"2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"}
s=json.loads(os.environ["AQ19C_CANDIDATE_SOURCE"]);raw={k:v.encode() for k,v in s.items()}
assert set(raw)==set(pins) and all(hashlib.sha256(raw[k]).hexdigest()==v for k,v in pins.items())
def open_fixed(p,mode="r",*args,**kwargs):
 if str(p.parent)!="/aq19c_virtual" or p.name not in raw or mode!="rb":raise OSError("only_fixed_virtual_readonly_bytes")
 return io.BytesIO(raw[p.name])
pathlib.Path.open=open_fixed
__file__="/aq19c_virtual/gap_closure.py"
exec(compile(raw["gap_closure.py"],__file__,"exec"))
"""
WRAP="BOOT="+repr(BOOT)+"\n"+r"""
import sys,os,json,subprocess,resource,time,base64,pathlib
data=sys.stdin.buffer.read(4194305)
if len(data)>4194304:raise SystemExit(125)
cmd=[sys.executable,"-I","-B","-c",BOOT] if "AQ19C_CANDIDATE_SOURCE" in os.environ else [sys.executable,"-I","-B",str(pathlib.Path(os.environ["AQ19C_FIXED_ROOT"])/"gap_closure.py")]
def limit():
 resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728));resource.setrlimit(resource.RLIMIT_CPU,(10,10));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
started=time.monotonic();timeout=False
try:
 r=subprocess.run(cmd,input=data,capture_output=True,timeout=15,preexec_fn=limit)
 out,err,rc=r.stdout,r.stderr,r.returncode
except subprocess.TimeoutExpired as exc:
 timeout=True;out,err,rc=exc.stdout or b"",exc.stderr or b"",None
u=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({"out":base64.b64encode(out).decode(),"stderr_bytes":len(err),"exit":rc,"timed_out":timeout,"elapsed_ms":round((time.monotonic()-started)*1000,3),"peak_rss_kib":u.ru_maxrss,"cpu_seconds":round(u.ru_utime+u.ru_stime,6)}))
"""
def launch(data,root,source):
    if len(data)>MAX_INPUT:raise ValueError("input_cap")
    env={"PATH":os.defpath,"LC_ALL":"C.UTF-8","TZ":"UTC"}
    if source is not None:env["AQ19C_CANDIDATE_SOURCE"]=source
    else:env["AQ19C_FIXED_ROOT"]=root
    p=subprocess.run([sys.executable,"-I","-B","-c",WRAP],env=env,input=data,capture_output=True,timeout=20)
    if p.returncode or p.stderr:raise ValueError("measurement_wrapper_failed")
    z=json.loads(p.stdout);out=base64.b64decode(z.pop("out"),validate=True)
    return z,out
def check(case,rep,root,source):
    name,data,e,req,parts=case;z,out=launch(data,root,source);problems=[]
    def need(v,msg):
        if not v:problems.append(msg)
    need(not z["timed_out"],"wall_timeout");need(z["exit"]==(2 if e["error"] else 0),"exit")
    need(z["stderr_bytes"]==0 and len(out)<=MAX_OUTPUT,"stderr_or_output_budget")
    need(0<z["peak_rss_kib"]<=AS//1024,"rss_budget")
    try:r=json.loads(out)
    except ValueError:r={};problems.append("invalid_receipt")
    before=after=gained=lost=retained=None;strict_verified=False
    if e["error"]:
        need(r.get("error")==e["error"] and r.get("detail")==e["detail"],"fatal_reason")
        need(not any(k in r for k in ("before_preview","after_preview","conservation","strict_ordered_verification")),"fatal_withheld")
    else:
        need(r.get("schema")=="AQ03-V3-C-gap-closure-receipt-1" and r.get("status")=="comparison_complete","comparison_status")
        need(r.get("manifest_sha256")==req["manifest_sha256"],"manifest_binding")
        need(r.get("original_stream_reconstructed") is False and r.get("original_stream_verified") is False and "whole_original_stream_aggregate" in r and r["whole_original_stream_aggregate"] is None,"original_stream_invariant")
        for side in ("before","after"):
            actual=r.get(side+"_preview",{});want=e[side]
            need(r.get(side+"_snapshot_canonical_sha256")==sha(compact(req[side])) and r.get(side+"_preview_sha256")==sha(compact(actual)),side+"_hash")
            need(actual.get("manifest_anchor_matched") is True and actual.get("manifest_sha256")==req["manifest_sha256"],side+"_anchor")
            need(actual.get("whole_stream_verified") is False and "joined" in actual and actual["joined"] is None and "whole_stream_aggregate" in actual and actual["whole_stream_aggregate"] is None,side+"_whole_null")
            for key,val in (("valid_ordinals",want["valid"]),("missing_ordinals",want["missing"]),("quarantined_ordinals",want["quarantine"]),("extra_ordinals",want["extra"])):
                need(actual.get(key)==val,side+"_"+key)
            got=actual.get("verified_subset",{})
            need(type(got) is dict and got.get("ordinals")==want["valid"] and got.get("totals")==want["totals"],side+"_independent_quality")
            for i in want["valid"]:
                f=[x for x in actual.get("frames",[]) if x["ordinal"]==i]
                p=parts[i-1]
                need(len(f)==1 and f[0]["disposition"]=="verified" and f[0]["raw_sha256"]==sha(p[0]) and f[0]["raw_bytes"]==len(p[0]) and f[0]["logical_chunks_sha256"]==p[1],side+"_raw_logical_identity")
            for i in want["quarantine"]:
                f=[x for x in actual.get("frames",[]) if x["ordinal"]==i]
                need(bool(f) and all(x["disposition"] in ("quarantined_duplicate","quarantined") for x in f),side+"_quarantine")
        before=e["before"]["valid"];after=e["after"]["valid"];gained=e["gained"];lost=e["lost"];retained=e["retained"]
        for k,v in (("retained_verified",retained),("gained_verified",gained),("lost_verified",lost),("missing_to_verified",e["missing_to_verified"]),("quarantine_to_verified",e["quarantine_to_verified"]),("transitions",e["transitions"]),("coverage_change",e["coverage"]),("conservation",e["conserved"])):
            need(r.get(k)==v,k)
        strict=r.get("strict_ordered_verification",{});strict_verified=strict.get("verified") is True
        need(strict.get("ran") is e["strict"] and strict.get("verified") is e["strict"],"strict_gate")
        need(r.get("producer_calls")=={"B_preview":2,"A_strict":int(e["strict"])},"actual_producer_calls")
        if e["strict"]:
            need(strict.get("declared_ordinals")==[1,2,3] and strict.get("declared_order_quality_totals")==e["after"]["totals"] and strict.get("temporary_validation_envelope_sha256")==e["temporary_sha"],"strict_independent_envelope")
            need(type(strict.get("strict_A_receipt_sha256")) is str and len(strict["strict_A_receipt_sha256"])==64,"strict_receipt_hash")
        else:
            need(strict.get("declared_order_quality_totals") is None and not strict.get("declared_ordinals") and "temporary_validation_envelope_sha256" not in strict,"strict_withheld")
    return {"case":name,"repetition":rep,"wire_bytes":len(data),"wire_sha256":sha(data),"response_bytes":len(out),"response_sha256":sha(out),
            "before_verified":before,"after_verified":after,"gained":gained,"lost":lost,"retained":retained,"strict_verified":strict_verified,
            "expected_error":e["error"],"passed":not problems,"problems":problems,**z}
def audit(n,repeats):
    mode,root,source=sources();cases=fixtures(n);runs=[check(c,i,root,source) for i in range(1,repeats+1) for c in cases]
    summaries=[]
    for c in cases:
        a=[r for r in runs if r["case"]==c[0]]
        summaries.append({"case":c[0],"samples":len(a),"median_ms":statistics.median(r["elapsed_ms"] for r in a),
                          "max_peak_rss_kib":max(r["peak_rss_kib"] for r in a),"distinct_response_sha256":len({r["response_sha256"] for r in a})})
    return {"schema":"AQ19-V3-C-gap-fault-audit","source_commit":SRC_COMMIT,"source_pins":PINS,"execution_mode":mode,
            "measurement_scope":"Linux single-child wrapper RUSAGE_CHILDREN peak RSS KiB and elapsed wall including child startup/pipe capture; fixture generator and wrapper excluded. Observed output cap after capture, not universal performance or pipe-memory guarantee.",
            "host":{"system":platform.system(),"machine":platform.machine(),"python":platform.python_version()},
            "limits":{"input_bytes":MAX_INPUT,"observed_output_bytes":MAX_OUTPUT,"child_address_space":AS,"child_cpu_seconds":CPU,"child_wall_seconds":WALL},
            "rows_per_part":n,"repeats":repeats,"case_count":len(cases),"actual_child_invocations":len(runs),"runs":runs,"case_summaries":summaries,
            "all_cases_passed":all(r["passed"] for r in runs) and all(x["distinct_response_sha256"]==1 for x in summaries)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--rows-per-part",type=int,default=10000);p.add_argument("--repeats",type=int,default=2);a=p.parse_args()
    try:
        if not sys.platform.startswith("linux") or not 1<=a.rows_per_part<=10000 or not 1<=a.repeats<=3:raise ValueError("bounds")
        sources()
    except (ValueError,OSError):
        print(json.dumps({"error":"bounds_or_source_pin","actual_child_invocations":0}));return 2
    try:r=audit(a.rows_per_part,a.repeats);print(json.dumps(r,sort_keys=True,indent=2));return 0 if r["all_cases_passed"] else 2
    except (ValueError,OSError,subprocess.TimeoutExpired) as e:
        print(json.dumps({"error":str(e),"measurement_incomplete":True,"actual_child_invocations":None}));return 2
if __name__=="__main__":sys.exit(main())
