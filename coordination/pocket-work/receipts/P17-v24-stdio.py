"""Fresh local stdio verification of fixed v24 fictional arithmetic."""
import subprocess,sys,json,pathlib
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
p={"earned":89995,"maximum":100000,"threshold_percent":"90","places":2,"mode":"half_even"}
a={"items":[{"id":"A","maximum":4,"weight":4},{"id":"B","maximum":4,"weight":1},{"id":"C","maximum":4,"weight":7}],"observations":[{"id":"A","earned":3},{"id":"B","earned":0}],"threshold_percent":"70","places":2,"mode":"half_even"}
good=[("math.synthetic_percentage_threshold",p),("math.synthetic_weighted_component_coverage",a)]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"]
results=[];pos=neg=0
for v in versions:
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,(name,args) in enumerate(good,3):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":args}})
 for i,(name,args) in enumerate(good,5):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":dict(args,threshold_percent="101")}})
 result=subprocess.run(base+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 reply=list(map(json.loads,result.stdout.splitlines()));assert len(reply)==6
 init,ls,rr,cc,e1,e2=reply
 assert init["result"]["serverInfo"]["version"]=="24.0.0"
 assert init["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==89 and all(n in names for n,_ in good)
 r=json.loads(rr["result"]["content"][0]["text"]);x=json.loads(cc["result"]["content"][0]["text"])
 assert F(r["percent_exact"])==F(17999,200) and r["display_percent"]=="90.00" and r["rounding_changes_threshold"] is True and r["meets_exact"] is False
 s=x["summary"];assert s["weight_coverage"]=="5/12" and s["observed_score"]["percent_exact"]=="60" and F(s["lower_percent"])==25 and F(s["upper_percent"])==F(250,3) and s["threshold_state"]=="unresolved"
 assert [row["status"] for row in x["items"]]==["observed","observed","absent"]
 assert all(e["error"]["code"]==-32602 for e in [e1,e2])
 pos+=2;neg+=2;results.append((r,x))
 assert results[-1]==results[0]
print(json.dumps({"fresh_sessions":5,"descriptors":89,"positive":pos,"refusals":neg,"requests":versions,"future_request_fallback":"2025-11-25","local_only":True,"exact_threshold_and_coverage":True}))
