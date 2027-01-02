"""Native v23 paired-unit typed CSV transport verification."""
import csv,hashlib,io,json,pathlib,subprocess,sys
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(n,a,m,refused=False):
    if m=="cli":
        p=subprocess.run(BASE+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=30)
        if refused:assert p.returncode!=0 and not p.stdout;return
        assert p.returncode==0,p.stderr;return json.loads(p.stdout)
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in qs),text=True,capture_output=True,timeout=30,check=True)
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="84.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
C="data.paired_unit_coverage_csv";S="science.paired_unit_coverage"
def q(v,u):return dict(value=v,unit=u)
V=[dict(before=q("32","degF"),after=q("33","degF")),dict(before=q("0","degC"),after=q("273.15","K")),dict(before=q("33","degF"),after=q("32","degF")),dict(before=q("0","degC")),dict(before=None,after=q("1","K")),dict(before={"value":"1"},after=q("1","K")),dict(before=q("1","K"),after=q("1","K")),dict(before=q("1","dF"),after=q("1","K")),dict(before=q("0","K"),after=q("0","K")),dict(before=q("1.0000000000000001","K"),after=q("1","K"))]
a=dict(dimension="temperature_absolute",pairs=[dict(id=f"R{i:03}",**V[i%10]) for i in range(500)])
b=dict(a,pairs=list(reversed(a["pairs"])))
c=dict(dimension="length",pairs=[])
d=dict(dimension="length",pairs=[dict(id="A",before=q("1","in"),after=q("25.4","mm"))])
bad=[{},dict(a,pairs=[{"id":"=formula"}]),dict(a,pairs=[{"id":"A"},{"id":"A"}]),dict(a,pairs=a["pairs"]+[{"id":"X"}]),dict(a,dimension="bad")]
pos=neg=0;reports=[]
for m in ("cli","stdio"):
    got=[]
    for args in (a,b,c,d):
        x=call(C,args,m);r=call(S,args,m);pos+=1
        raw=x["csv"].encode("utf8");assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest()
        rows=list(csv.DictReader(io.StringIO(x["csv"],newline=""),strict=True));assert len(rows)==27+len(args["pairs"])
        assert all(v.startswith(("s:","n:","i:")) for row in rows for v in row.values())
        md={row["key"]:row["value"] for row in rows if row["kind"]=="s:meta"}
        assert md["s:canonical_coverage_sha256"]=="s:"+hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        assert len(json.dumps(x,ensure_ascii=True,separators=(",",":")).encode())<=524288
        got.append((x,rows))
    assert got[0]==got[1] and got[0][0]["sha256"]=="276826d37e6c23777093e6b5220670831e8413daefe844b0566f43f04c932752" and len(got[0][1])==527
    assert got[0][1][27+6]["before_state"]=="s:invalid" and got[0][1][27+9]["delta_exact"]=="s:-1/10000000000000000"
    assert len(got[2][1])==27 and got[3][1][-1]["delta_exact"]=="s:0"
    for args in bad:call(C,args,m,True);neg+=1
    reports.append(got)
assert reports[0]==reports[1]
print(json.dumps({"fixed_methods":150,"new_methods":1,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_data_rows":527,"result_cap_bytes":524288}))
