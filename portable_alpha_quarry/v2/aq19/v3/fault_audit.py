"""Fixed Linux same-host synthetic fault containment audit for pinned AQ03 V3."""
import argparse,hashlib,json,os,pathlib,platform,resource,signal,statistics,sys,tempfile,time

HERE=pathlib.Path(__file__).resolve().parent
CANDIDATE=HERE/"candidate"/"split_custody.py"
PINS={"split_custody.py":"a2c5df1a22594ebb0f3e211d0b501093fcc56185bc2a2538ae20ce82f616b0d5",
      "pinned_csvqa.py":"2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"}
SOURCE_COMMIT="235473a5458e5960445a6009bc150f129d7c8d2d"
WALL=15.0
CPU=10
AS=128*1024*1024
OUTPUT=1024*1024
MAX_INPUT=8*1024*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def line(o):return json.dumps(o,sort_keys=True,separators=(",",":")).encode("ascii")+b"\n"
def pinned():
    for name,digest in PINS.items():
        with (CANDIDATE.parent/name).open("rb") as f:b=f.read(32769)
        if len(b)>32768 or sha(b)!=digest:raise ValueError("candidate_source_pin")
def frame(ordinal,data):
    return line({"ordinal":ordinal,"bytes":len(data)})+data
def declaration(parts):
    return {"schema":"AQ03-V3-parts-1","header":["id","value"],"numeric":["value"],"chunk_rows":8192,
            "parts":[{"ordinal":i,"bytes":len(p),"sha256":sha(p)} for i,p in enumerate(parts,1)]}
def wire(parts):
    return line(declaration(parts))+b"".join(frame(i,p) for i,p in enumerate(parts,1))
def fixtures(n):
    # Independent sequence arithmetic: exactly n records per part, all finite.
    parts=[b"id,value\n"+b"".join(f"{j*n+i},{-3*(j*n+i)-7}\n".encode("ascii") for i in range(n)) for j in range(3)]
    base=wire(parts); total={"rows":3*n,"numeric_cells":3*n,"width_mismatch":0,"missing":0,
         "nonfinite":0,"invalid_numeric":0,"parse_anomalies":0,"encoding_anomalies":0,"limit_anomalies":0,
         "parts":3,"bytes":sum(map(len,parts))}
    h=line(declaration(parts)); f1,f2,f3=(frame(i,p) for i,p in enumerate(parts,1))
    tampered=base[:-2]+(b"8" if base[-2:-1]==b"9" else b"9")+base[-1:]
    utf=parts[:2]+[parts[2]+b"999999,invalid-\xff\n"]
    limit=parts[:2]+[parts[2]+b"999999,"+b"x"*65537+b"\n"]
    oversize=declaration(parts[:1]);oversize["parts"][0]["bytes"]=33554433
    excess=declaration(parts[:1])
    excess["parts"]=[{"ordinal":i,"bytes":33554432,"sha256":"0"*64} for i in range(1,10)]
    cases=[
      ("valid",base,"ok",3,parts,total,None),
      ("truncated_tail",base[:-1],"truncated_part",2,parts,None,"partial_raw"),
      ("tampered_tail",tampered,"raw_digest_mismatch",2,parts,None,"digest_mismatch"),
      ("late_utf8",wire(utf),"logical_incomplete",2,utf,None,"utf8"),
      ("late_record_limit",wire(limit),"logical_incomplete",2,limit,None,"record_limit"),
      ("oversize_part",line(oversize),"manifest_invalid",0,[],None,None),
      ("oversize_total",line(excess),"manifest_invalid",0,[],None,None),
      ("missing_tail",h+f1+f2,"missing_part",2,parts,None,None),
      ("reordered_tail",h+f1+f2+frame(2,parts[2]),"unexpected_ordinal",2,parts,None,None),
      ("trailing",base+b"x","trailing_bytes",3,parts,None,None)]
    return cases
def launch(data):
    # Caller cannot choose command, target, PID or resource limits. All payloads
    # generated locally. Parent owns this exact pid and reaps every child.
    if len(data)>MAX_INPUT:raise ValueError("audit_input_cap")
    with tempfile.TemporaryFile() as src,tempfile.TemporaryFile() as dst,tempfile.TemporaryFile() as err:
        src.write(data);src.seek(0);src.flush()
        start=time.monotonic();pid=os.fork()
        if pid==0:
            try:
                os.dup2(src.fileno(),0);os.dup2(dst.fileno(),1);os.dup2(err.fileno(),2)
                resource.setrlimit(resource.RLIMIT_AS,(AS,AS))
                resource.setrlimit(resource.RLIMIT_CPU,(CPU,CPU))
                resource.setrlimit(resource.RLIMIT_FSIZE,(OUTPUT,OUTPUT))
                resource.setrlimit(resource.RLIMIT_CORE,(0,0))
                os.execv(sys.executable,[sys.executable,"-I","-B",str(CANDIDATE)])
            except BaseException:
                os._exit(125)
        timed=False;reaped=False
        try:
            while True:
                child,status,usage=os.wait4(pid,os.WNOHANG)
                if child==pid:
                    reaped=True;break
                if time.monotonic()-start>=WALL:
                    timed=True
                    try:os.kill(pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    _,status,usage=os.wait4(pid,0);reaped=True;break
                time.sleep(0.005)
        finally:
            if not reaped:
                try:os.kill(pid,signal.SIGKILL)
                except ProcessLookupError:pass
                os.wait4(pid,0)
        elapsed=(time.monotonic()-start)*1000
        dst.seek(0);out=dst.read(OUTPUT+1);err.seek(0);stderr=err.read(OUTPUT+1)
        return out,stderr,os.waitstatus_to_exitcode(status),timed,elapsed,usage
def execute_case(case,repetition,n):
    name,data,why,accepted,parts,total,detail=case
    out,err,rc,timed,elapsed,usage=launch(data)
    problems=[]
    def require(ok,reason):
        if not ok:problems.append(reason)
    require(not timed,"wall_timeout")
    require(rc==(0 if why=="ok" else 2),"unexpected_exit")
    require(len(out)<=OUTPUT and not err,"unexpected_stderr_or_output_limit")
    require(0<usage.ru_maxrss<=AS//1024,"peak_rss_budget")
    # No genuine service claims; all expected schema assertions use independent
    # synthetic counts, hashes, and framing cases above.
    receipt={}
    try:
        x=json.loads(out)
        if type(x) is not dict:raise ValueError
        receipt=x
    except (ValueError,UnicodeError,RecursionError):problems.append("invalid_receipt")
    require(receipt.get("schema")=="AQ03-V3-parts-receipt-1","receipt_schema")
    require(receipt.get("complete") is (why=="ok"),"completion_flag")
    require(receipt.get("reason")== (None if why=="ok" else why),"reason")
    require("joined" in receipt and receipt.get("joined")==total,"joined_totals_or_withholding")
    evidence=receipt.get("parts",[])
    if type(evidence) is not list:evidence=[];problems.append("invalid_parts")
    actual=sum(1 for r in evidence if type(r) is dict and r.get("accepted") is True)
    require(actual==accepted,"accepted_count")
    for i in range(min(actual,len(parts),len(evidence))):
        r=evidence[i]
        require(r.get("accepted") is True and r.get("ordinal")==i+1 and r.get("raw_complete") is True,"accepted_ordinal")
        require(r.get("raw_bytes")==len(parts[i]) and r.get("raw_sha256")==sha(parts[i]),"accepted_raw_identity")
        logical=r.get("logical",{})
        require(logical.get("rows")==n and logical.get("numeric_cells")==n and logical.get("complete") is True,"accepted_logical_counts")
    if len(evidence)>actual:
        last=evidence[-1];require(last.get("accepted") is False,"refused_part_mark")
        if detail=="partial_raw":
            require(last.get("raw_complete") is False and last.get("raw_bytes")==len(parts[-1])-1,"truncated_raw_length")
            require(last.get("raw_sha256")==sha(parts[-1][:-1]),"truncated_digest")
        elif detail=="digest_mismatch":
            require(last.get("raw_complete") is True and last.get("raw_bytes")==len(parts[-1]),"tamper_length")
            require(last.get("raw_sha256")==sha(parts[-1][:-2]+(b"8" if parts[-1][-2:-1]==b"9" else b"9")+parts[-1][-1:]) and last.get("raw_sha256")!=sha(parts[-1]),"tamper_digest")
        elif detail in ("utf8","record_limit"):
            require(last.get("raw_complete") is True and last.get("raw_sha256")==sha(parts[-1]),"malformed_full_raw_identity")
            require(last.get("logical",{}).get("complete") is False and last.get("logical",{}).get("reason")==detail,"logical_refusal_reason")
    elif detail is not None:problems.append("missing_refused_part_receipt")
    return {"case":name,"repetition":repetition,"expected_reason":why,"actual_reason":receipt.get("reason"),
       "wire_bytes":len(data),"wire_sha256":sha(data),"response_sha256":sha(out),"response_bytes":len(out),
       "exit":rc,"timed_out":timed,"elapsed_ms":round(elapsed,3),"peak_rss_kib":usage.ru_maxrss,
       "cpu_seconds":round(usage.ru_utime+usage.ru_stime,6),"accepted_parts":actual,
       "joined":receipt.get("joined"),"passed":not problems,"problems":problems}
def preflight(n,repeats):
    if not sys.platform.startswith("linux") or not hasattr(os,"wait4"):raise ValueError("linux_wait4_required")
    if not 1<=n<=100000 or not 1<=repeats<=3:raise ValueError("bounds")
    pinned()
def audit(n,repeats):
    cases=fixtures(n)
    runs=[execute_case(c,rep,n) for rep in range(1,repeats+1) for c in cases]
    summary=[]
    for c in cases:
        v=[x for x in runs if x["case"]==c[0]]
        summary.append({"case":c[0],"samples":len(v),"median_ms":statistics.median(x["elapsed_ms"] for x in v),
            "max_peak_rss_kib":max(x["peak_rss_kib"] for x in v),"distinct_response_sha256":len({x["response_sha256"] for x in v})})
    all_pass=all(r["passed"] for r in runs) and all(x["distinct_response_sha256"]==1 for x in summary)
    return {"schema":"AQ19-V3-A-fault-audit","synthetic":True,"source_commit":SOURCE_COMMIT,"source_pins":PINS,
       "host":{"system":platform.system(),"machine":platform.machine(),"python":platform.python_version()},
       "limits":{"wall_seconds":WALL,"child_cpu_seconds":CPU,"address_space_bytes":AS,"file_output_bytes":OUTPUT,"input_bytes":MAX_INPUT},
       "measurement_scope":"Linux wait4 child max-RSS KiB; includes startup/fork, producer excluded; wall includes process start, polling and reaping. Not a universal performance guarantee.",
       "rows_per_part":n,"repeats":repeats,"case_count":len(cases),"actual_child_invocations":len(runs),
       "completed_valid_controls":sum(r["passed"] and r["expected_reason"]=="ok" for r in runs),
       "fail_closed_controls":sum(r["passed"] and r["expected_reason"]!="ok" for r in runs),
       "all_cases_passed":all_pass,"runs":runs,"case_summaries":summary}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows-per-part",type=int,default=100000)
    p.add_argument("--repeats",type=int,default=2)
    a=p.parse_args()
    try:preflight(a.rows_per_part,a.repeats)
    except (OSError,ValueError) as e:
        print(json.dumps({"error":str(e),"actual_child_invocations":0},sort_keys=True));return 2
    try:r=audit(a.rows_per_part,a.repeats);rc=0 if r["all_cases_passed"] else 2
    except (OSError,ValueError) as e:r={"error":str(e),"actual_child_invocations":None,"measurement_incomplete":True};rc=2
    print(json.dumps(r,sort_keys=True,indent=2));return rc
if __name__=="__main__":sys.exit(main())
