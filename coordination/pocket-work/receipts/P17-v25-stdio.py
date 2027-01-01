"""Fresh local stdio verification of fixed v25 typed fictional component CSV."""
import subprocess,sys,json,pathlib,csv,io,hashlib
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
a={"items":[{"id":"A","maximum":4,"weight":4},{"id":"B","maximum":4,"weight":1},{"id":"C","maximum":4,"weight":7}],"observations":[{"id":"A","earned":3},{"id":"B","earned":0}],"threshold_percent":"70","places":2,"mode":"half_even"}
good=[("math.synthetic_weighted_component_coverage",a),("data.synthetic_weighted_component_csv",a)]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"]
results=[];pos=neg=0
for v in versions:
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,(name,args) in enumerate(good,3):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":args}})
 for i,(name,args) in enumerate(good,5):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":dict(args,threshold_percent="101")}})
 result=subprocess.run(base+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 reply=list(map(json.loads,result.stdout.splitlines()));assert len(reply)==6
 init,ls,rr,cc,e1,e2=reply
 assert init["result"]["serverInfo"]["version"]=="25.0.0"
 assert init["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==90 and all(n in names for n,_ in good)
 r=json.loads(rr["result"]["content"][0]["text"]);x=json.loads(cc["result"]["content"][0]["text"])
 s=r["summary"];assert s["weight_coverage"]=="5/12" and F(s["upper_percent"])==F(250,3)
 raw=x["csv"].encode();assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest()
 rows=list(csv.DictReader(io.StringIO(x["csv"],newline=""),strict=True));assert len(rows)==23
 assert rows[19]["detail_value"]=="sha256:"+hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
 assert rows[21]["earned_json"]=="json:0" and rows[22]["earned_type"]=="absent" and rows[22]["earned_json"]==""
 assert all(e["error"]["code"]==-32602 for e in [e1,e2])
 pos+=2;neg+=2;results.append((r,x))
 assert results[-1]==results[0]
print(json.dumps({"fresh_sessions":5,"descriptors":90,"positive":pos,"refusals":neg,"requests":versions,"future_request_fallback":"2025-11-25","local_only":True,"typed_csv_rows":23,"exact_coverage_digest":True}))
