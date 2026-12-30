"""Exercise actual local MCP stdio entrypoint. Public metadata reads only."""
import json, subprocess, sys, hashlib
from datetime import datetime,timezone
from pocket_executor import digest

vectors=[
 ("pocket.overview",{}),
 ("pocket.search",{"query":"Serena","kind":"adapter","limit":2}),
 ("pocket.get",{"query":"Serena","kind":"adapter"}),
 ("github.repository",{"repo":"reppiks490/Icarus-engine"}),
 ("github.commit",{"repo":"reppiks490/Icarus-engine","ref":"main"}),
 ("github.pull_request",{"repo":"reppiks490/Icarus-engine","number":336}),
 ("huggingface.model",{"model":"Qwen/Qwen3-0.6B"}),
 ("huggingface.dataset",{"dataset":"HuggingFaceFW/fineweb"}),
 ("math.summary",{"values":[1,2,3,4,5]}),
 ("math.sha256",{"text":"Pocket to Infinity"}),
]
req=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"PocketVerification","version":"0.1"}}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"}]
for i,(route,args) in enumerate(vectors,3):req.append({"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":route,"arguments":args,"mode":"execute"}}})
req.append({"jsonrpc":"2.0","id":100,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"github.push","arguments":{},"mode":"execute"}}})
p=subprocess.run([sys.executable,"mcp_stdio.py"],input="\n".join(json.dumps(x) for x in req)+"\n",capture_output=True,text=True,check=True,timeout=150)
out={r["id"]:r for r in map(json.loads,p.stdout.splitlines())}
receipts=[]
for i,(route,args) in enumerate(vectors,3):
    d=json.loads(out[i]["result"]["content"][0]["text"])
    if d.get("status")=="EXECUTED":assert d["result_sha256"]==digest(d["result"])
    # Keep only route receipt and small public proof fields. Drop raw catalog payloads.
    data=d.pop("result",None)
    if isinstance(data,dict):
        keys=("name","version","counts","query","count","full_name","sha","number","state","id","modelId","minimum","maximum","mean","sha256")
        d["proof_summary"]={k:data[k] for k in keys if k in data}
        if route=="pocket.get":d["proof_summary"]["returned_keys"]=list(data)
    receipts.append(d);print(route,d["status"],d.get("proof_summary",{}))
blocked=json.loads(out[100]["result"]["content"][0]["text"]);assert blocked["status"]=="UNBOUND" and not blocked["attempted"]
open("live_receipts.json","w").write(json.dumps({"captured_at":datetime.now(timezone.utc).isoformat(),"transport":"local MCP stdio 2025-11-25","allowance":"no paid calls or credentials","receipts":receipts,"blocked_control":blocked},indent=2)+"\n")
print("PASS",sum(r["status"]=="EXECUTED" for r in receipts),"/",len(receipts))
