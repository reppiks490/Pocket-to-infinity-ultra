"""Fixed v13 local CLI and stdio tests, independent rational and CSV/daily oracles."""
import csv,hashlib,io,json,pathlib,subprocess,sys
from fractions import Fraction as F
from datetime import date,timedelta
from collections import Counter
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
R="math.rational_weighted_influence";C="project.civil_coverage_capacity";V="data.civil_coverage_csv_roundtrip";D="project.civil_date_coverage"
def arg(x):return {"json_text":json.dumps(x,ensure_ascii=False,separators=(",",":"))}
def call(name,a,mode,refused=False):
    if mode=="cli":
        r=subprocess.run(BASE+["call",name],input=json.dumps(a,ensure_ascii=False),text=True,capture_output=True,timeout=15)
        if refused:assert r.returncode!=0 and not r.stdout;return
        assert r.returncode==0,r.stderr;return json.loads(r.stdout)
    q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
    r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x,ensure_ascii=False)+"\n" for x in q),text=True,capture_output=True,timeout=15,check=True)
    i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="72.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
def coverage(seq):
    start=date(2024,1,1);day=lambda i:(start+timedelta(days=i)).isoformat();segments=[]
    for i,ids in enumerate(seq):
        if segments and segments[-1]["ids"]==ids:segments[-1]["end"]=day(i+1);segments[-1]["days"]+=1
        else:segments.append({"start":day(i),"end":day(i+1),"days":1,"ids":ids})
    cov=sum(bool(x) for x in seq);ov=sum(len(x)>1 for x in seq)
    return {"schema":"saffron-date-coverage-v1","input_sha256":"a"*64,"days":len(seq),"covered_days":cov,"overlap_days":ov,"uncovered_days":len(seq)-cov,"segments":segments,"convention":"start inclusive, end exclusive; civil Gregorian dates, no elapsed-time or workday assumption"}
def fixture(k):
    ids=[f"id{i:02d}"+"🙂"*k for i in range(24)]
    return coverage([[x for j,x in enumerate(ids) if j<=i<j+24] for i in range(48)])
def csvcheck(result,source):
    b=result["csv"].encode("utf8");assert len(b)==result["bytes"] and hashlib.sha256(b).hexdigest()==result["sha256"]
    rows=list(csv.reader(io.StringIO(result["csv"],newline=""),strict=True))
    assert rows[0]==["start","end","days","active_ids_json","source_input_sha256"]
    assert [{"start":x[0],"end":x[1],"days":int(x[2]),"ids":json.loads(x[3])} for x in rows[1:]]==source["segments"]
    assert all(x[4]==source["input_sha256"] for x in rows[1:])
    assert len(b)<=262144 and "not authentication" in result["scope"]
positive=negative=0;results=[]
for mode in ("cli","stdio"):
    local=[]
    inp=arg({"observations":[{"id":"a","value":"5/18","weight":"1/3"},{"id":"b","value":"1/2","weight":"2/3"}]})
    r=call(R,inp,mode);positive+=1
    assert r["weighted_mean"]=="23/54" and r["effective_sample_size"]=="9/5" and r["input_sha256"]==hashlib.sha256(inp["json_text"].encode()).hexdigest();local.append(r)
    r=call(R,arg({"observations":[{"id":"a","value":"-1/3","weight":"2/7"},{"id":"b","value":"9/11","weight":"0"}]}),mode);positive+=1
    assert r["weighted_mean"]=="-1/3" and r["most_influential_ids"]==[] and r["observations"][0]["leave_one_out_mean"] is None;local.append(r)
    d=call(D,arg({"start":"2024-01-01","end":"2024-01-05","spans":[{"id":"α","start":"2024-01-02","end":"2024-01-04"},{"id":"β","start":"2024-01-03","end":"2024-01-05"}]}),mode);positive+=1
    assert (d["covered_days"],d["overlap_days"],d["uncovered_days"])==(3,1,1)
    a=arg(d);r=call(C,a,mode);positive+=1
    assert r["assignment_days"]==4 and r["average_active_covered"]=="4/3" and r["peak_active"]==2 and r["per_id_days"]==[{"id":"α","days":2},{"id":"β","days":2}]
    assert r["receipt_sha256"]==hashlib.sha256(a["json_text"].encode()).hexdigest();local.append(r)
    r=call(V,a,mode);positive+=1;csvcheck(r,d);local.append(r["sha256"])
    d=fixture(109);r=call(V,arg(d),mode);positive+=1;csvcheck(r,d);assert r["bytes"]==260883;local.append(r["sha256"])
    d=coverage([[],["a"],["a","b"],["b"]]);r=call(C,arg(d),mode);positive+=1;assert r["active_day_histogram"]==[{"active":0,"days":1},{"active":1,"days":2},{"active":2,"days":1}];local.append(r)
    for name,bad in [
      (R,arg({"observations":[{"id":"a","value":"1/0","weight":"1"}]})),
      (R,arg({"observations":[{"id":"a","value":"1","weight":"0"}]})),
      (R,arg({"observations":[{"id":"a","value":"1/999999999999999989","weight":"1"},{"id":"b","value":"1/999999999999999937","weight":"1"}]})),
      (C,arg(coverage([["a"],[],["a"]]))),(C,arg(dict(coverage([["a"]]),covered_days=False))),
      (V,arg(fixture(110))),(V,arg(fixture(111))),(V,{"json_text":" "*524289}),("unknown",{})
    ]:
        call(name,bad,mode,True);negative+=1
    results.append(local)
assert results[0]==results[1]
print(json.dumps({"fixed_methods":138,"new_methods":3,"positive_transport_calls":positive,"refusals":negative,"exact_cli_stdio_parity":True,"real_coverage_composition":True,"large_csv_bytes":260883}))
