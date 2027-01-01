"""Fresh local stdio verification for fixed native v23 CSV and coverage."""
import subprocess,sys,json,pathlib,csv,io,hashlib
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
a={"dimension":"temperature_absolute","pairs":[{"id":"A","before":{"value":"32","unit":"degF"},"after":{"value":"33","unit":"degF"}},{"id":"B","before":{"value":"32","unit":"degF"}}]}
good=[("science.paired_unit_coverage",a),("data.paired_unit_coverage_csv",a)]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"]
results=[];pos=neg=0
for v in versions:
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,(name,args) in enumerate(good,3):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":args}})
 for i,(name,args) in enumerate(good,5):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":dict(args,dimension="bad")}})
 result=subprocess.run(base+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 reply=list(map(json.loads,result.stdout.splitlines()));assert len(reply)==6
 init,ls,rr,cc,e1,e2=reply
 assert init["result"]["serverInfo"]["version"]=="23.0.0"
 assert init["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==87 and all(n in names for n,_ in good)
 r=json.loads(rr["result"]["content"][0]["text"]);x=json.loads(cc["result"]["content"][0]["text"])
 assert r["summary"]["comparable_fraction"]=="1/2" and F(r["summary"]["delta_sum_exact"])==F(5,9)
 raw=x["csv"].encode();assert x["bytes"]==len(raw) and x["sha256"]==hashlib.sha256(raw).hexdigest()
 rows=list(csv.DictReader(io.StringIO(x["csv"],newline=""),strict=True));assert len(rows)==29
 md={z["key"]:z["value"] for z in rows if z["kind"]=="s:meta"}
 assert md["s:canonical_coverage_sha256"]=="s:"+hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
 assert rows[27]["delta_exact"]=="s:5/9" and rows[28]["after_state"]=="s:not_supplied"
 assert all(e["error"]["code"]==-32602 for e in [e1,e2])
 pos+=2;neg+=2;results.append((r,x))
 assert results[-1]==results[0]
print(json.dumps({"fresh_sessions":5,"descriptors":87,"positive":pos,"refusals":neg,"requests":versions,"future_request_fallback":"2025-11-25","local_only":True,"typed_csv_rows":29,"exact_coverage_digest":True}))
