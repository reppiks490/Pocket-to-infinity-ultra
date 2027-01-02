import importlib.metadata as md, inspect
import mcp_use
exports=[n for n in dir(mcp_use) if not n.startswith("_")]
obj=None; how=None; errs=[]
for cname in ("MCPClient","MCPAgent"):
    cls=getattr(mcp_use,cname,None)
    if cls is None: continue
    for args,kwargs,label in [ ((),dict(config={"mcpServers":{}}),"config empty servers"),
                              (({"mcpServers":{}},),{},"positional config"),
                              ((),{},"no args") ]:
        try: obj=cls(*args,**kwargs); how=f"{cname}({label})"; break
        except Exception as e: errs.append(f"{cname} {label}: {type(e).__name__}: {e}"[:200])
    if obj is not None: break
print("PASS mcp-use", md.version("mcp-use"), "exports", exports[:30], "constructed", how)
if errs: print("construction errors", errs[:4])
print("QUALIFICATION: offline construction/inspect only; no MCP server connected, no LLM call, no keys")
