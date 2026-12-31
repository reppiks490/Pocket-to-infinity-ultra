"""AQ19 V3-B independent fixed recovery-preview fault and resource audit (Linux)."""
import argparse,base64,hashlib,io,json,os,pathlib,platform,statistics,subprocess,sys
PINS={"recovery_preview.py":"1fd35dace2900382d39139d51e4518086d2d253ebdefc40edca6ccec7e31f819",
      "pinned_split_custody.py":"a2c5df1a22594ebb0f3e211d0b501093fcc56185bc2a2538ae20ce82f616b0d5",
      "pinned_csvqa.py":"2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"}
SRC_COMMIT="97089ad923500a1a2609c66c170b9e14c452b9f8"
FIELDS=("rows","width_mismatch","numeric_cells","missing","nonfinite","invalid_numeric","parse_anomalies","encoding_anomalies","limit_anomalies")
MAX_INPUT=8*1024*1024; MAX_OUTPUT=1024*1024; CHUNK=8192
AS=128*1024*1024;CPU=10;WALL=15
def sha(b):return hashlib.sha256(b).hexdigest()
def compact(o):return json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")
def line(o):return compact(o)+b"\n"
def frame(i,b,declared=None):return line({"ordinal":i,"bytes":len(b) if declared is None else declared})+b
def part(n,i):
    # Independently generate simple synthetic CSV and canonical record commitments.
    # No candidate scanner involved in the expected hashes or quality totals.
    rows=[];tot={k:0 for k in FIELDS};raw=[b"id,value\n"];logical=hashlib.sha256()
    for j in range(n):
        v=str(i*n+j);kind=j%5
        row=[v, str(-3*(i*n+j)-7)] if kind==0 else [v,""] if kind==1 else [v,"NaN"] if kind==2 else [v,"bad"] if kind==3 else [v]
        raw.append((",".join(row)+"\n").encode("ascii"));rows.append(row)
        tot["rows"]+=1
        if kind==4:tot["width_mismatch"]+=1
        else:
            tot["numeric_cells"]+=1
            if kind:tot[{1:"missing",2:"nonfinite",3:"invalid_numeric"}[kind]]+=1
    for start in range(0,n,CHUNK):
        chunk=rows[start:start+CHUNK];dig=hashlib.sha256()
        for row in chunk:
            b=json.dumps(row,ensure_ascii=True,separators=(",",":")).encode("ascii");dig.update(len(b).to_bytes(8,"big"));dig.update(b)
        logical.update(line({"type":"chunk","index":start//CHUNK+1,"rows":len(chunk),"sha256":dig.hexdigest()}))
    data=b"".join(raw);tot.update(parts=1,bytes=len(data))
    return data,logical.hexdigest(),tot
def manifest(parts):
    return {"schema":"AQ03-V3-recovery-manifest-1","header":["id","value"],"numeric":["value"],"chunk_rows":CHUNK,
        "parts":[{"ordinal":i,"bytes":len(p[0]),"raw_sha256":sha(p[0]),"logical_chunks_sha256":p[1]} for i,p in enumerate(parts,1)]}
def envelope(m,pin=None):
    return line({"schema":"AQ03-V3-recovery-preview-1","manifest":m,"manifest_sha256":sha(compact(m)) if pin is None else pin})
def seq_manifest(parts):
    return line({"schema":"AQ03-V3-parts-1","header":["id","value"],"numeric":["value"],"chunk_rows":CHUNK,
       "parts":[{"ordinal":i,"bytes":len(p[0]),"sha256":sha(p[0])} for i,p in enumerate(parts,1)]})
def totals(parts,ids):
    t={k:0 for k in FIELDS+("parts","bytes")}
    for i in ids:
        for k in t:t[k]+=parts[i-1][2][k]
    return t
def fixtures(n):
    p=[part(n,i) for i in range(3)];m=manifest(p);h=envelope(m);f=[frame(i,x[0]) for i,x in enumerate(p,1)]
    b=p[1][0];mut=b[:-2]+(b"8" if b[-2:-1]==b"9" else b"9")+b[-1:]
    if mut==b:raise ValueError("tamper_fixture")
    out=[]
    def add(name,wire,valid,missing,quarantine,extra=(),reason=None,status=None,mode="preview",detail=None):
        status=status or ("all_expected_valid_preview" if valid==[1,2,3] and not extra else "incomplete_preview")
        out.append((name,mode,wire,{"status":status,"valid":valid,"missing":missing,"quarantine":quarantine,"extra":list(extra),"reason":reason,
            "total":totals(p,valid) if valid is not None else None,"detail":detail,"expected_pins":{i:{"raw_sha256":sha(p[i-1][0]),"raw_bytes":len(p[i-1][0]),"logical_chunks_sha256":p[i-1][1]} for i in valid} if valid is not None else {}}))
    add("valid_ordered",h+b"".join(f),[1,2,3],[],[])
    add("reordered",h+f[2]+f[0]+f[1],[1,2,3],[],[],detail="order")
    add("missing_middle",h+f[0]+f[2],[1,3],[2],[])
    add("duplicate_expected",h+f[0]+f[1]+f[1]+f[2],[1,3],[],[2],detail="duplicate")
    add("duplicate_tampered",h+f[0]+f[1]+frame(2,mut)+f[2],[1,3],[],[2],detail="duplicate_tampered")
    add("extra",h+b"".join(f)+frame(7,b"extra\n"),[1,2,3],[],[],[7])
    add("raw_tamper",h+f[0]+frame(2,mut)+f[2],[1,3],[],[2],detail="raw")
    mm=json.loads(compact(m));mm["parts"][1]["logical_chunks_sha256"]="0"*64
    add("logical_pin_mismatch",envelope(mm)+b"".join(f),[1,3],[],[2],detail="logical")
    add("manifest_stale_pin",envelope(mm,sha(compact(m)))+b"".join(f),None,None,None,reason="manifest_pin_mismatch",status="refused")
    add("late_malformed_frame",h+f[0]+b"{invalid}\n",None,None,None,reason="frame_invalid",status="refused",detail="pending")
    add("truncated_tail",h+f[0]+f[1]+f[2][:-1],[1,2],[],[3],detail="truncated")
    altered=p[1][0].replace(b"id,value\n",b"name,value\n",1);hp=list(p);hp[1]=(altered,p[1][1],p[1][2])
    add("header_mismatch",envelope(manifest(hp))+f[0]+frame(2,altered)+f[2],[1,3],[],[2],detail="header")
    bad=p[2][0]+b"late,\xff\n";bp=list(p);bp[2]=(bad,p[2][1],p[2][2])
    add("late_utf8",envelope(manifest(bp))+f[0]+f[1]+frame(3,bad),[1,2],[],[3],detail="utf8")
    add("oversize_frame",h+f[0]+frame(2,b"",33554433),None,None,None,reason="frame_invalid",status="refused",detail="pending")
    s=seq_manifest(p)
    add("sequential_ordered",s+b"".join(f),[1,2,3],[],[],status="complete",mode="sequential")
    add("sequential_reordered",s+f[2]+f[0]+f[1],None,None,None,reason="unexpected_ordinal",status="refused",mode="sequential")
    add("sequential_missing",s+f[0],None,None,None,reason="missing_part",status="refused",mode="sequential")
    return out
def sources():
    env=os.environ.get("AQ19B_CANDIDATE_SOURCE")
    if env is not None:
        raw=json.loads(env);need=type(raw) is dict and set(raw)==set(PINS)
        if not need or any(type(raw[k]) is not str or sha(raw[k].encode())!=v for k,v in PINS.items()):raise ValueError("candidate_source_pin")
        return "in_memory_exact_source_virtual_readonly_adjacent_pins",None
    root=pathlib.Path(__file__).resolve().parent/"candidate"
    for k,v in PINS.items():
        with (root/k).open("rb") as f:b=f.read(32769)
        if len(b)>32768 or sha(b)!=v:raise ValueError("candidate_source_pin")
    return "physical_adjacent_pins",str(root)
# Fixed child program used only when the worker filesystem is read-only.
# Virtual adjacent reads are bounded fixed bytes, with exact original pin checks
# still performed inside unmodified candidate code. No real paths accessed.
BOOT=r"""
import os,sys,json,io,pathlib,hashlib
pins={"recovery_preview.py":"1fd35dace2900382d39139d51e4518086d2d253ebdefc40edca6ccec7e31f819","pinned_split_custody.py":"a2c5df1a22594ebb0f3e211d0b501093fcc56185bc2a2538ae20ce82f616b0d5","pinned_csvqa.py":"2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"}
s=json.loads(os.environ["AQ19B_CANDIDATE_SOURCE"]);raw={k:v.encode() for k,v in s.items()}
assert set(raw)==set(pins) and all(hashlib.sha256(raw[k]).hexdigest()==v for k,v in pins.items())
def open_fixed(p,mode="r",*a,**kw):
    if str(p.parent)!="/aq19b_virtual" or p.name not in raw or mode!="rb":raise OSError("only_fixed_virtual_readonly_bytes")
    return io.BytesIO(raw[p.name])
pathlib.Path.open=open_fixed
name={"preview":"recovery_preview.py","sequential":"pinned_split_custody.py"}[os.environ["AQ19B_CHILD_MODE"]]
__file__="/aq19b_virtual/"+name
exec(compile(raw[name],__file__,"exec"))
"""
WRAP=r"""
import sys,os,json,subprocess,resource,time,base64,pathlib
data=sys.stdin.buffer.read(8388609)
if len(data)>8388608:raise SystemExit(125)
mode=os.environ["AQ19B_CHILD_MODE"]
assert mode in ("preview","sequential")
name={"preview":"recovery_preview.py","sequential":"pinned_split_custody.py"}[mode]
cmd=[sys.executable,"-I","-B","-c",os.environ["AQ19B_FIXED_BOOT"]] if "AQ19B_CANDIDATE_SOURCE" in os.environ else [sys.executable,"-I","-B",str(pathlib.Path(os.environ["AQ19B_FIXED_ROOT"])/name)]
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
def launch(mode,data,root):
    if not len(data)<=MAX_INPUT:raise ValueError("input_cap")
    env=dict(os.environ,AQ19B_CHILD_MODE=mode,AQ19B_FIXED_BOOT=BOOT)
    if root is not None:env["AQ19B_FIXED_ROOT"]=root
    p=subprocess.run([sys.executable,"-I","-B","-c",WRAP],env=env,input=data,capture_output=True,timeout=20)
    if p.returncode or p.stderr:raise ValueError("measurement_wrapper_failed")
    q=json.loads(p.stdout);out=base64.b64decode(q.pop("out"),validate=True)
    return q,out
def check(case,rep,root):
    name,mode,data,w=case;z,out=launch(mode,data,root);problems=[]
    def need(v,e):
        if not v:problems.append(e)
    need(not z["timed_out"],"wall_timeout")
    expected=0 if w["status"] in ("all_expected_valid_preview","complete") else 2
    need(z["exit"]==expected,"exit");need(z["stderr_bytes"]==0 and len(out)<=MAX_OUTPUT,"stderr_or_output_budget")
    need(0<z["peak_rss_kib"]<=AS//1024,"rss_budget")
    try:r=json.loads(out);need(type(r) is dict,"receipt_type")
    except ValueError:r={};problems.append("invalid_receipt")
    whole=None;verified=None
    if mode=="preview":
        whole=r.get("whole_stream_verified") is False and "whole_stream_aggregate" in r and r["whole_stream_aggregate"] is None and "joined" in r and r["joined"] is None
        need(whole,"whole_stream_invariant")
        need(r.get("schema")=="AQ03-V3-recovery-preview-receipt-1" and r.get("status")==w["status"] and r.get("reason")==w["reason"],"status_reason")
        for k,v in (("valid_ordinals",w["valid"]),("missing_ordinals",w["missing"]),("quarantined_ordinals",w["quarantine"])):
            need(r.get(k)==v,k)
        need(r.get("extra_ordinals")==w["extra"] if w["valid"] is not None else r.get("extra_ordinals") is None,"extra_ordinals")
        sub=r.get("verified_subset")
        if w["valid"] is None:need(sub is None,"subset_withheld")
        else:
            verified=len(w["valid"]);need(type(sub) is dict and sub.get("ordinals")==w["valid"] and sub.get("totals")==w["total"],"subset_ground_truth")
        frames=r.get("frames",[]);detail=w["detail"]
        for i,pin in w["expected_pins"].items():
            selected=[f for f in frames if f["ordinal"]==i]
            need(len(selected)==1 and selected[0]["raw_complete"] is True and selected[0]["disposition"]=="verified" and all(selected[0].get(k)==x for k,x in pin.items()),"verified_raw_logical_identity")
        if detail=="order":need([x["ordinal"] for x in frames]==[3,1,2],"arrival_order")
        if detail in ("duplicate","duplicate_tampered"):
            du=[x for x in frames if x["ordinal"]==2];need(len(du)==2 and all(x["disposition"]=="quarantined_duplicate" and x["reason"]=="duplicate_ordinal" for x in du),"all_duplicates_quarantined")
            if detail=="duplicate_tampered":need({x["individual_reason"] for x in du}=={None,"raw_digest_mismatch"},"individual_reason_preserved")
        detail_reasons={"raw":(2,"raw_digest_mismatch"),"logical":(2,"logical_digest_mismatch"),"header":(2,"header_mismatch"),"truncated":(3,"truncated_part"),"utf8":(3,"logical_incomplete")}
        if detail in detail_reasons:
            i,c=detail_reasons[detail];f=[x for x in frames if x["ordinal"]==i]
            need(len(f)==1 and f[0]["reason"]==c,"individual_fault_reason")
            if detail=="truncated" and f:need(f[0]["raw_complete"] is False and f[0]["raw_bytes"]==f[0]["declared_bytes"]-1,"truncated_length")
            if detail=="utf8" and f:need(f[0]["logical"]["reason"]=="utf8","utf8_reason")
        if detail=="pending":need(len(frames)==1 and all(x["disposition"]=="pending_preview" for x in frames),"pending_on_late_fatal")
        need(r.get("manifest_anchor_matched") is (name!="manifest_stale_pin"),"manifest_anchor")
        if w["valid"] is not None:
            need(r.get("all_expected_parts_valid") is (w["valid"]==[1,2,3]),"all_expected")
            need(r.get("all_supplied_frames_complete") is (detail!="truncated"),"supplied_complete")
    else:
        need(r.get("schema")=="AQ03-V3-parts-receipt-1" and r.get("complete") is (w["status"]=="complete") and r.get("reason")==w["reason"],"sequential_status")
        need(r.get("joined")==w["total"],"sequential_join_or_withheld")
    return {"case":name,"mode":mode,"repetition":rep,"wire_bytes":len(data),"wire_sha256":sha(data),
       "response_bytes":len(out),"response_sha256":sha(out),"verified_parts":verified,"whole_null":whole,
       "subset_totals":r.get("verified_subset",{}).get("totals") if isinstance(r.get("verified_subset"),dict) else None,
       "joined":r.get("joined"),"expected_status":w["status"],"expected_reason":w["reason"],"passed":not problems,"problems":problems,**z}
def audit(n,repeats):
    mode,root=sources();cases=fixtures(n);runs=[check(c,i,root) for i in range(1,repeats+1) for c in cases]
    summaries=[]
    for c in cases:
        a=[r for r in runs if r["case"]==c[0]]
        summaries.append({"case":c[0],"samples":len(a),"median_ms":statistics.median(r["elapsed_ms"] for r in a),
                          "max_peak_rss_kib":max(r["peak_rss_kib"] for r in a),"distinct_response_sha256":len({r["response_sha256"] for r in a})})
    return {"schema":"AQ19-V3-B-recovery-fault-audit","source_commit":SRC_COMMIT,"source_pins":PINS,"execution_mode":mode,
      "measurement_scope":"Linux single-child wrapper RUSAGE_CHILDREN peak RSS KiB and elapsed wall including child startup/pipe capture; producer and wrapper excluded. Observed output cap after capture, not a universal performance or pipe-memory guarantee.",
      "host":{"system":platform.system(),"machine":platform.machine(),"python":platform.python_version()},
      "limits":{"input_bytes":MAX_INPUT,"observed_output_bytes":MAX_OUTPUT,"child_address_space":AS,"child_cpu_seconds":CPU,"child_wall_seconds":WALL},
      "rows_per_part":n,"repeats":repeats,"case_count":len(cases),"actual_child_invocations":len(runs),
      "runs":runs,"case_summaries":summaries,"all_cases_passed":all(r["passed"] for r in runs) and all(x["distinct_response_sha256"]==1 for x in summaries)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--rows-per-part",type=int,default=10000);p.add_argument("--repeats",type=int,default=2);a=p.parse_args()
    try:
        if not sys.platform.startswith("linux") or not 1<=a.rows_per_part<=100000 or not 1<=a.repeats<=3:raise ValueError("bounds")
        sources()
    except (ValueError,OSError):print(json.dumps({"error":"bounds_or_source_pin","actual_child_invocations":0}));return 2
    try:r=audit(a.rows_per_part,a.repeats);print(json.dumps(r,sort_keys=True,indent=2));return 0 if r["all_cases_passed"] else 2
    except (ValueError,OSError,subprocess.TimeoutExpired) as e:print(json.dumps({"error":str(e),"measurement_incomplete":True,"actual_child_invocations":None}));return 2
if __name__=="__main__":sys.exit(main())
