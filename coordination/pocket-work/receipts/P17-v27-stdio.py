"""Fresh local protocol proof for v27 bounded ordinary craft coverage."""
import json,sys,pathlib,subprocess
from fractions import Fraction as F
base=[sys.executable,"-I","-B",str(pathlib.Path(sys.argv[1]).resolve())]
n="math.ordinary_craft_pack_coverage"
def req(p,z="1",v="0"):return dict(batches=1,items=[dict(id="paper",unit="sheet",per_batch=p,pack_size=z)],stock=[dict(id="paper",unit="sheet",available=v)])
good=[req("0.300000000000000000000000000001","0.1"),req("1",v=None)]
bad=[req("9007199254740992"),req("1","0")]
versions=["2024-11-05","2025-03-26","2025-06-18","2025-11-25","2026-07-28"]
pos=neg=0;results=[]
for v in versions:
 q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":v}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
 for i,a in enumerate(good+bad,3):q.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":n,"arguments":a}})
 r=subprocess.run(base+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,text=True,timeout=30,check=True)
 i,ls,a,b,e1,e2=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="27.0.0" and i["result"]["protocolVersion"]==(v if v!="2026-07-28" else "2025-11-25")
 names=[t["name"] for t in ls["result"]["tools"]];assert len(names)==len(set(names))==92 and n in names
 x,y=[json.loads(z["result"]["content"][0]["text"]) for z in (a,b)]
 assert x["summary"]["known_packs"]==4 and F(x["items"][0]["plan"]["remaining"])==F("0.4")-F(good[0]["items"][0]["per_batch"])
 assert y["items"][0]["status"]=="null_quantity" and y["items"][0]["plan"] is None and y["summary"]["known_packs"]==0 and not y["summary"]["all_items_planned"]
 assert e1["error"]["code"]==e2["error"]["code"]==-32602
 pos+=2;neg+=2;results.append((x,y));assert results[0]==results[-1]
print(json.dumps(dict(fresh_sessions=5,descriptors=92,positive=pos,refusals=neg,requests=versions,future_request_fallback="2025-11-25",local_only=True,installed_host_activation=False)))
