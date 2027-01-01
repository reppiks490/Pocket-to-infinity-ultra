"""Fresh local stdio protocol compatibility replay, fixed reviewed v22 methods."""
import subprocess,sys,json,pathlib
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
p={"dimension":"temperature_absolute","before":{"value":"32","unit":"degF"},"after":{"value":"33","unit":"degF"}}
a={"dimension":p["dimension"],"pairs":[{"id":"A","before":p["before"],"after":p["after"]},{"id":"B","before":p["before"]}]}
good=[("science.paired_ordinary_unit_compare",p),("science.paired_unit_coverage",a)]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"]
results=[];pos=neg=0
for v in versions:
 qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,(name,args) in enumerate(good,3):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":args}})
 for i,(name,args) in enumerate(good,5):qs.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":name,"arguments":dict(args,dimension="bad")}})
 result=subprocess.run(base+["mcp"],input="".join(json.dumps(q)+"\n" for q in qs),capture_output=True,text=True,timeout=30,check=True)
 reply=list(map(json.loads,result.stdout.splitlines()));assert len(reply)==6
 init,ls,rr,cc,e1,e2=reply
 assert init["result"]["serverInfo"]["version"]=="22.0.0"
 assert init["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==86 and all(n in names for n,_ in good)
 r=json.loads(rr["result"]["content"][0]["text"]);x=json.loads(cc["result"]["content"][0]["text"])
 assert F(r["delta_exact"])==F(5,9) and r["decimal_pair_eligible"] is False
 assert x["summary"]["comparable_fraction"]=="1/2" and F(x["summary"]["delta_sum_exact"])==F(5,9)
 assert all(e["error"]["code"]==-32602 for e in [e1,e2])
 pos+=2;neg+=2;results.append((r,x))
 assert results[-1]==results[0]
print(json.dumps({"fresh_sessions":5,"descriptors":86,"positive":pos,"refusals":neg,"requests":versions,"future_request_fallback":"2025-11-25","local_only":True}))
