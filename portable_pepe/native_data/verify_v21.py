"""Exact native roadmap observation and typed CSV transport verification."""
import csv,hashlib,io,json,pathlib,subprocess,sys,copy
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(n,a,m,refused=False):
    if m=="cli":
        p=subprocess.run(BASE+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=30)
        if refused:assert p.returncode!=0 and not p.stdout;return
        assert p.returncode==0,p.stderr;return json.loads(p.stdout)
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in qs),text=True,capture_output=True,timeout=30,check=True)
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="56.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
S="study.roadmap_observation";C="data.roadmap_observation_csv"
def task(i,owner="Team A",title="Task",days=1,depends=None):return dict(id=i,title=title,owner=owner,days=days,depends=depends or [])
a=dict(plan=dict(start="2026-12-28",holidays=["2027-01-01"],tasks=[task("A",days=2),task("B",days=3,depends=["A"]),task("C","Team B",days=4)]),observations=[dict(id="A",reported_days=0),dict(id="B",reported_days=5)])
b=dict(plan=dict(start="2026-12-28",holidays=[],tasks=[task(f"T{i:02}",f"Owner {i:02}",'=title, "é" 🐸' if i==0 else "Task") for i in range(40)]),observations=[])
c=dict(plan=dict(start="2026-12-28",holidays=[],tasks=[task(f"A{i}",["Team A","ＴＥＡＭ A"][i%2]) for i in range(6)]),observations=[{"id":"A1"},{"id":"A2","reported_days":None},{"id":"A3","reported_days":True},{"id":"A4","reported_days":0},{"id":"A5","reported_days":12}])
d=copy.deepcopy(a);d["plan"]["tasks"].reverse();d["observations"].reverse()
bad=[{},dict(a,observations=[{"id":"UNKNOWN"}]),dict(a,observations=[{"id":"A"},{"id":"A"}]),dict(a,observations=[{"id":"A","extra":1}]),dict(a,plan=dict(a["plan"],start="9999-12-31"))]
pos=neg=0;reports=[]
for m in ("cli","stdio"):
    got=[]
    for a0 in (a,b,c,d):
        r=call(S,a0,m);x=call(C,a0,m);pos+=2
        raw=x["csv"].encode("utf8");assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest()
        rows=list(csv.DictReader(io.StringIO(x["csv"],newline=""),strict=True));assert len(rows)==19+13*len(r["owner_groups"])+len(r["tasks"])
        assert all(v.startswith(("s:","n:","i:")) for row in rows for v in row.values())
        md={row["key"]:row["value"] for row in rows if row["kind"]=="s:meta"}
        assert md["s:canonical_observation_sha256"]=="s:"+hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        assert len(json.dumps(x,ensure_ascii=True,separators=(",",":")).encode())<=524288
        got.append((r,x,rows))
    assert got[0][0]["summary"]["coverage_fraction"]=="2/3" and got[0][0]["summary"]["variance_days"]==0
    assert len(got[1][2])==579 and got[1][0]["summary"]["reported_days"] is None
    assert got[1][2][-40]["title"]=='s:=title, "é" 🐸'
    assert len(got[2][0]["owner_groups"])==1 and all(v==1 for v in got[2][0]["summary"]["states"].values())
    assert got[0]==got[3]
    for a0 in bad:
        for name in (S,C):call(name,a0,m,True);neg+=1
    reports.append(got)
assert reports[0]==reports[1]
print(json.dumps({"fixed_methods":122,"new_methods":2,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_data_rows":579,"result_cap_bytes":524288}))
