"""Exact native admission and typed CSV transport checks."""
import csv,hashlib,io,json,pathlib,subprocess,sys
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(n,a,m,refused=False):
    if m=="cli":
        p=subprocess.run(BASE+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=30)
        if refused:assert p.returncode!=0 and not p.stdout;return
        assert p.returncode==0,p.stderr;return json.loads(p.stdout)
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in qs),text=True,capture_output=True,timeout=30,check=True)
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="76.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
S="study.paired_run_admission";C="data.paired_run_admission_csv"
a={"before":[{"id":"a","value":"0"},{"id":"b","value":None},{"id":"c","value":"🐸"},{"id":"d"}],"after":[{"id":"a","value":"1"},{"id":"b","value":""},{"id":"e","value":"1.0000000000000001"}]}
b={"before":[{"id":"A"+str(i).zfill(3),"value":"0"} for i in range(500)],"after":[{"id":"B"+str(i).zfill(3),"value":"-1e9"} for i in range(500)]}
cases=[a,b,{"before":[],"after":[]},{"before":[{"id":"x","value":"0"},{"id":"y","value":"-1e9"}],"after":[{"id":"y","value":"0"},{"id":"x","value":"0.1"}]}]
bad=[{"before":[{"id":"bad","value":"x"*4097}],"after":[]},{"before":[{"id":"a"},{"id":"a"}],"after":[]},{"before":[{"id":"a","value":"\ud800"}],"after":[]},{"before":[{"id":"=foo"}],"after":[]}]
reports=[];pos=neg=0
for m in ("cli","stdio"):
    got=[]
    for a0 in cases:
        r=call(S,a0,m);x=call(C,a0,m);pos+=2
        raw=x["csv"].encode("utf8");assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest()
        rows=list(csv.DictReader(io.StringIO(x["csv"],newline=""),strict=True));assert len(rows)==28+r["summary"]["union_ids"]
        assert all(v.startswith(("s:","n:","i:","b:")) for row in rows for v in row.values())
        md={row["key"]:row["value"] for row in rows if row["kind"]=="s:meta"}
        assert md["s:canonical_admission_sha256"]=="s:"+hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        assert len(json.dumps(x,ensure_ascii=True,separators=(",",":")).encode())<=524288
        got.append((r,x))
    assert got[0][0]["summary"]["eligible_fraction"]=="1/5" and got[1][0]["summary"]["union_ids"]==1000
    assert got[2][0]["summary"]["eligible_fraction"] is None and got[3][0]["summary"]["all_ready"] is True
    for a0 in bad:
        for name in (S,C):call(name,a0,m,True);neg+=1
    reports.append(got)
assert reports[0]==reports[1]
print(json.dumps({"fixed_methods":142,"new_methods":2,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_union_ids":1000,"result_cap_bytes":524288}))
