"""Standalone backend MCP provider with direct typed public read/local-compute tools.
All tools use actual built-in Executor handlers. No mocks or credentials.
"""
import json,sys
from pocket_executor import Executor
from mcp_dispatch import validate_json
def obj(properties,required=()):return {"type":"object","properties":properties,"required":list(required),"additionalProperties":False}
S={"type":"string","minLength":1,"maxLength":201}
SCHEMAS={
 "pocket_overview":("pocket.overview",obj({})),
 "pocket_search":("pocket.search",obj({"query":{"type":"string","maxLength":512,"minLength":1},"kind":{"type":"string"},"limit":{"type":"integer","minimum":1,"maximum":20}},["query"])),
 "pocket_get":("pocket.get",obj({"query":{"type":"string","minLength":1,"maxLength":512},"kind":{"type":"string"}},["query"])),
 "github_repository":("github.repository",obj({"repo":S},["repo"])),
 "github_commit":("github.commit",obj({"repo":S,"ref":S},["repo","ref"])),
 "github_pull_request":("github.pull_request",obj({"repo":S,"number":{"type":"integer","minimum":1,"maximum":10000000}},["repo","number"])),
 "huggingface_model":("huggingface.model",obj({"model":S},["model"])),
 "huggingface_dataset":("huggingface.dataset",obj({"dataset":S},["dataset"])),
 "math_summary":("math.summary",obj({"values":{"type":"array","items":{"type":"number"},"minItems":1,"maxItems":1000}},["values"])),
 "math_sha256":("math.sha256",obj({"text":{"type":"string","maxLength":16000}},["text"]))
}
e=Executor()
def dispatch(q):
    if not isinstance(q,dict) or "id" not in q:return None
    i=q["id"];m=q.get("method");a=q.get("params") or {}
    def ok(x):return {"jsonrpc":"2.0","id":i,"result":x}
    if m=="initialize":return ok({"protocolVersion":"2025-11-25","capabilities":{"tools":{}},"serverInfo":{"name":"pocket-public-provider","version":"0.2"}})
    if m=="tools/list":return ok({"tools":[{"name":k,"description":e.routes[route].description,"inputSchema":schema} for k,(route,schema) in SCHEMAS.items()]})
    if m=="tools/call" and a.get("name") in SCHEMAS:
        route,schema=SCHEMAS[a["name"]];args=a.get("arguments",{})
        try:
            validate_json(args,schema)
            r=e.run(route,args,"execute")
        except Exception:r={"status":"REFUSED","detail":"invalid typed arguments"}
        return ok({"structuredContent":r,"content":[{"type":"text","text":json.dumps(r,ensure_ascii=False)}],"isError":r.get("status")!="EXECUTED"})
    return {"jsonrpc":"2.0","id":i,"error":{"code":-32601,"message":"method/tool not found"}}
if __name__=="__main__":
    for line in sys.stdin:
        try:r=dispatch(json.loads(line))
        except Exception:r={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"invalid request"}}
        if r is not None:print(json.dumps(r,ensure_ascii=False),flush=True)
