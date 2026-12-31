"""Fresh-process benchmark of three bounded ordinary local methods in native v16."""
import csv,hashlib,io,json,pathlib,statistics,subprocess,sys,time
from fractions import Fraction
BASE=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve()/"native_data.py")]
def run(n,a,m,refusal=False):
    start=time.perf_counter()
    if m=="cli":
        p=subprocess.run(BASE+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=15)
        elapsed=(time.perf_counter()-start)*1000
        if refusal:assert p.returncode!=0 and not p.stdout;return None,elapsed
        assert p.returncode==0,p.stderr;return json.loads(p.stdout),elapsed
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in qs),text=True,capture_output=True,timeout=15,check=True)
    elapsed=(time.perf_counter()-start)*1000
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="16.0.0"
    if refusal:assert z["error"]["code"]==-32602;return None,elapsed
    return json.loads(z["result"]["content"][0]["text"]),elapsed
O="research.abstract_order_compare";S="media.silent_cue_lanes";D="science.observed_interval_depth"
labels=["C"+str(i) for i in range(128)]
order={"left":{"work":"Abstract","source":"Left","scope":"complete","contributors":labels},"right":{"work":"Abstract","source":"Right","scope":"complete","contributors":labels[::-1]}}
lanes={"duration_frames":1024,"cues":[{"id":"C"+str(i),"start":i,"end":i+512,"text":"Original silent cue"} for i in range(512)]}
depth={"start_second":0,"end_second":2048,"series":"Synthetic","intervals":[{"id":"I"+str(i),"series":"Synthetic","start":i*2,"end":i*2+2,"unit":"in" if i%2 else "mm","depth":"0.125" if i%4 else None} for i in range(1024)]}
cases=[(O,order),(S,lanes),(D,depth)]
bad=[(O,{**order,"right":order["left"]}),(S,{**lanes,"duration_frames":1}),(D,{**depth,"end_second":1})]
def check(n,r):
    if n==O:assert r["inversions"]==128*127//2 and r["status"]=="literal_disagreement"
    elif n==S:
        assert r["lane_count"]==512 and len(r["assignments"])==512
        assert len(list(csv.DictReader(io.StringIO(r["timing_csv"]))))==512
    else:
        assert r["observed_seconds"]==1536 and r["null_seconds"]==512 and r["gap_seconds"]==0
        assert Fraction(r["known_depth_mm"])==512*Fraction(127,40)+256*Fraction(1,8)
results=[]
for n,a in cases:
    c,ct=run(n,a,"cli");s,st=run(n,a,"stdio");check(n,c);assert c==s
    results.append({"tool":n,"cli_ms":round(ct,2),"stdio_ms":round(st,2),"result_sha256":hashlib.sha256(json.dumps(c,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()})
for n,a in bad:
    for m in ("cli","stdio"):run(n,a,m,True)
print(json.dumps({"source_commit":"63c979ba2947a2a0d543e421f247fc14d03aea6b","positive_calls":6,"refusals":6,"results":results,"median_cli_ms":round(statistics.median(r["cli_ms"] for r in results),2),"median_stdio_ms":round(statistics.median(r["stdio_ms"] for r in results),2),"scope":"Abstract labels, original silent metadata, synthetic depths; no identity inference, audio/video output, prediction, host or network benchmark."},indent=2))
