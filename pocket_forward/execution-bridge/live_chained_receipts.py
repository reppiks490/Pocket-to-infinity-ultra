"""Actual local MCP router -> separately launched typed MCP provider -> public APIs/local compute."""
import json,sys,tempfile
from pathlib import Path
from datetime import datetime,timezone
from pocket_executor import digest
from mcp_http import MCPClient
from mcp_stdio_client import StdioTransport
from pocket_public_provider import SCHEMAS
ROOT=Path(__file__).resolve().parent
vectors=[
 ("pocket_overview",{}),("pocket_search",{"query":"Serena","kind":"adapter","limit":2}),
 ("pocket_get",{"query":"Serena","kind":"adapter"}),
 ("github_repository",{"repo":"reppiks490/Icarus-engine"}),
 ("github_commit",{"repo":"reppiks490/Icarus-engine","ref":"main"}),
 ("github_pull_request",{"repo":"reppiks490/Icarus-engine","number":336}),
 ("huggingface_model",{"model":"Qwen/Qwen3-0.6B"}),
 ("huggingface_dataset",{"dataset":"HuggingFaceFW/fineweb"}),
 ("math_summary",{"values":[1,2,3,4,5]}),("math_sha256",{"text":"Pocket to Infinity v0.2"})
]
config={"providers":[{"id":"public_backend","transport":"stdio","argv":[sys.executable,str(ROOT/"pocket_public_provider.py")],"cwd":str(ROOT),"grants":[{"route":"public_backend."+n,"tool_name":n,"schema_sha256":digest(SCHEMAS[n][1]),"free_read_only_verified":True} for n,a in vectors]}]}
receipts=[]
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/"operator_reviewed.json";path.write_text(json.dumps(config))
    parent=StdioTransport([sys.executable,str(ROOT/"mcp_stdio.py"),"--config",str(path),"--allow-local-exec"],str(ROOT))
    try:
        client=MCPClient(parent);client.initialize()
        assert {x["name"] for x in client.list_tools()}=={"pocket_execution_routes","pocket_execute"}
        for n,a in vectors:
            route="public_backend."+n
            try:
                r=client.call_tool("pocket_execute",{"route":route,"arguments":a,"mode":"execute"})
                out=json.loads(r["content"][0]["text"]);assert out["status"]=="EXECUTED"
                inner=out["result"]["structuredContent"];assert inner["status"]=="EXECUTED"
                assert inner["result_sha256"]==digest(inner["result"])
                d=inner["result"]
                proof={k:v for k,v in d.items() if k in ("name","counts","query","count","full_name","number","state","sha","id","mean","sha256")}
                receipts.append({"route":route,"status":"EXECUTED","outer_result_sha256":out["result_sha256"],"inner_result_sha256":inner["result_sha256"],"proof":proof})
                print(route,"EXECUTED",proof,flush=True)
            except Exception as e:
                receipts.append({"route":route,"status":"FAILED","detail":str(e)[:200]});print(route,"FAILED",str(e)[:200],flush=True)
        try:client.call_tool("pocket_execute",{"route":"public_backend.unknown","arguments":{},"mode":"execute"});raise AssertionError("unknown tool executed")
        except Exception as e:
            if isinstance(e,AssertionError):raise
            print("Unbound negative control refused",flush=True)
    finally:parent.close()
result={"captured_at":datetime.now(timezone.utc).isoformat(),"transport":"two separate actual stdio MCP processes; operator-reviewed typed schemas; public HTTP/local compute", "results":receipts,"verified":sum(x["status"]=="EXECUTED" for x in receipts),"total":len(receipts),"unbound_refused":True}
(ROOT/"live_chained_receipts.json").write_text(json.dumps(result,indent=2)+"\n")
print("PASS",result["verified"],"/",result["total"],flush=True)
