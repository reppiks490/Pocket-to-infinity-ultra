"""Local MCP stdio server, legacy 2025 protocol. No remote public listener.
Use in an authorized MCP host that supports local tools. Free cloud host support not implied.
"""
import json,sys
if __name__ == "__main__":
    from pathlib import Path
    sys.dont_write_bytecode=True
    # Isolated mode removes the script directory from sys.path. Restore only
    # this reviewed bridge directory so the documented -I launcher works.
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from pocket_executor import Executor
from task_contract import TASK_TOOL
e=Executor()
journal=None
TOOLS=[
 {"name":"pocket_execution_routes","description":"List bound routes, or supply local_search with optional input field names for ranked local suggestions. Suggestions never execute.","inputSchema":{"type":"object","properties":{"local_search":{"type":"string","minLength":1,"maxLength":512},"fields":{"type":"array","maxItems":128,"items":{"type":"string","maxLength":80}},"query":{"type":"string","maxLength":256},"describe_route":{"type":"string"},"intent":{"type":"string","maxLength":512},"routing_options":{"type":"object"},"offset":{"type":"integer","minimum":0,"maximum":50000},"limit":{"type":"integer","minimum":1,"maximum":100}},"additionalProperties":False}},
 {"name":"pocket_execute","description":"Plan or actually execute an approved read-only/local computation route. Defaults to plan; explicit mode=execute calls only a bound tool.","inputSchema":{"type":"object","properties":{"route":{"type":"string"},"arguments":{"type":"object"},"steps":{"type":"array","minItems":1,"maxItems":128,"items":{"type":"object","properties":{"id":{"type":"string"},"route":{"type":"string"},"arguments":{"type":"object"},"when":{"type":"object","properties":{"$ref":{"type":"string"},"path":{"type":"string"},"equals":{"anyOf":[{"type":"null"},{"type":"boolean"},{"type":"number"},{"type":"string"}]}},"required":["$ref","path","equals"],"additionalProperties":False}},"required":["id","route","arguments"],"additionalProperties":False}},"controls":{"type":"object","properties":{"max_new_steps":{"type":"integer","minimum":1,"maximum":128},"checkpoint":{"type":"object"},"cancel":{"type":"boolean"},"outputs":{"type":"array","minItems":1,"maxItems":16,"items":{"type":"object","properties":{"name":{"type":"string"},"step":{"type":"string"},"path":{"type":"string","maxLength":512}},"required":["name","step","path"],"additionalProperties":False}}},"additionalProperties":False},"mode":{"type":"string","enum":["plan","execute"]}},"required":[],"additionalProperties":False}}
 ,TASK_TOOL
]
from local_exports import FILE_SCHEMA
from local_collection import SCHEMA as COLLECTION_SCHEMA
TOOLS[1]["inputSchema"]["properties"]["collection"]=COLLECTION_SCHEMA
TOOLS[1]["inputSchema"]["properties"]["local_file"]=FILE_SCHEMA
TOOLS[1]["description"]+=(" Or supply local_file alone and mode=plan for an offline export. "
                          "Repeat with local_file.review set to review_sha256 and mode=execute to get verified file bytes. "
                          "For up to six local exports supply collection.items instead. Review with collection.review.")
def reply(r, *, task_flows=None):
    from security_boundary import valid_rpc
    if not valid_rpc(r):return {"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Invalid Request"}}
    if "id" not in r:return None
    i=r["id"];method=r.get("method");p=r.get("params") or {}
    try:
        if method=="initialize":
            requested=p.get("protocolVersion")
            version=requested if requested in ("2025-03-26","2025-06-18","2025-11-25") else "2025-11-25"
            result={"protocolVersion":version,"capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"pocket-execution-bridge","version":"0.1.0"}}
        elif method=="ping":result={}
        elif method=="tools/list":result={"tools":TOOLS}
        elif method=="tools/call":
            name=p.get("name");a=p.get("arguments",{})
            if (name=="pocket_execute" and isinstance(a,dict) and set(a)<={"route","arguments","mode"}
                    and isinstance(a.get("route"),str) and a["route"].startswith("workflow.") and "arguments" in a):
                from local_recipes import bind
                a={"steps":bind(e,a["route"],a["arguments"]),"mode":a.get("mode","plan")}
            if name=="pocket_execution_routes" and isinstance(a,dict) and set(a)=={"describe_route"}:
                if isinstance(a["describe_route"],str) and a["describe_route"].startswith("workflow."):
                    from local_recipes import describe
                    out=describe(e,a["describe_route"])
                else:
                    out=e.describe(a["describe_route"])
            elif name=="pocket_execution_routes" and isinstance(a,dict) and "local_search" in a and set(a)<={"local_search","fields","limit"}:
                from local_discovery import find
                from local_recipes import recipes
                out=find(e,{"query":a["local_search"],"fields":a.get("fields",[]),"limit":a.get("limit",8)},recipes())
            elif name=="pocket_execution_routes" and isinstance(a,dict) and "intent" in a and set(a)<={"intent","routing_options"}:
                from routing import recommendation
                out=recommendation(e,a["intent"],a.get("routing_options"))
            elif name=="pocket_execution_routes" and isinstance(a,dict) and set(a)<={"query","offset","limit"}:out=e.list_page(a.get("query",""),a.get("offset",0),a.get("limit",50))
            elif name=="pocket_execute" and isinstance(a,dict) and "collection" in a and set(a)<={"collection","mode"}:
                from local_collection import collect
                captured=[]
                out=collect(e,a,captured.append if journal else None)
                if journal:
                    for flow in captured:
                        try:out["journal_head_sha256"]=journal.append(flow)
                        except Exception:
                            out["journal_status"]="JOURNAL_FAILED_DO_NOT_REEXECUTE"
                            break
            elif name=="pocket_execute" and isinstance(a,dict) and "local_file" in a and set(a)<={"local_file","mode"}:
                from local_exports import export
                captured=[]
                out=export(e,a["local_file"],a.get("mode","plan"),captured.append)
                if journal and captured:
                    try:out["journal_head_sha256"]=journal.append(captured[0])
                    except Exception:out["journal_status"]="JOURNAL_FAILED_DO_NOT_REEXECUTE"
            elif name=="pocket_execute" and isinstance(a,dict) and set(a)<={"steps","mode","controls"} and "steps" in a:
                if "controls" in a and not isinstance(a["controls"],dict):return {"jsonrpc":"2.0","id":i,"error":{"code":-32602,"message":"Invalid controls"}}
                from workflow import run_workflow
                out=run_workflow(e,a["steps"],a.get("mode","plan"),a.get("controls"))
                if journal and a.get("mode")=="execute":
                    try:out["journal_head_sha256"]=journal.append(out)
                    except Exception:out["journal_status"]="JOURNAL_FAILED_DO_NOT_REEXECUTE"
            elif name=="pocket_execute" and isinstance(a,dict) and set(a)<={"route","arguments","mode"} and isinstance(a.get("route"),str) and "arguments" in a:
                out=e.run(a["route"],a["arguments"],a.get("mode","plan"))
                if journal and a.get("mode")=="execute":
                    try:out["journal_head_sha256"]=journal.append(out)
                    except Exception:out["journal_status"]="JOURNAL_FAILED_DO_NOT_REEXECUTE"
            elif name=="pocket_task" and isinstance(a,dict) and set(a)<={"request","mode"} and isinstance(a.get("request"),dict):
                from task_intelligence import run_task
                captured=[] if task_flows is None else task_flows
                out=run_task(e,a["request"],a.get("mode","plan"),capture_flow=captured.append)
                if journal and captured:
                    try:out["journal_head_sha256"]=journal.append(captured[0])
                    except Exception:out["journal_status"]="JOURNAL_FAILED_DO_NOT_REEXECUTE"
            else:return {"jsonrpc":"2.0","id":i,"error":{"code":-32602,"message":"Invalid tool or arguments"}}
            result={"content":[{"type":"text","text":json.dumps(out,ensure_ascii=False,allow_nan=False)}],"isError":(out.get("status") in ("REFUSED","UNBOUND","PROVIDER_FAILED","WORKFLOW_PARTIAL","TASK_BLOCKED","OUT_OF_SCOPE") or out.get("status")=="TASK_PARTIAL" and "collection" in a or out.get("output_status")=="OUTPUTS_UNAVAILABLE")}
        else:return {"jsonrpc":"2.0","id":i,"error":{"code":-32601,"message":"Method not found"}}
        return {"jsonrpc":"2.0","id":i,"result":result}
    except Exception:return {"jsonrpc":"2.0","id":i,"error":{"code":-32602,"message":"Invalid parameters"}}
if __name__=="__main__":
    import argparse,atexit,signal
    from runtime_config import Runtime
    parser=argparse.ArgumentParser();parser.add_argument("--config");parser.add_argument("--allow-local-exec",action="store_true");parser.add_argument("--receipt-log");parser.add_argument("--bundled-catalog");cli=parser.parse_args()
    if cli.config:
        runtime=Runtime.from_file(cli.config,cli.allow_local_exec);e=runtime.executor;atexit.register(runtime.close)
    if cli.bundled_catalog:
        from offline_catalog import Catalog
        catalog=Catalog(cli.bundled_catalog)
        e.routes.update(catalog.routes())
        e.skill_inventory=catalog.groups["skill"]
    if cli.receipt_log:
        from receipt_journal import Journal
        journal=Journal(cli.receipt_log);journal.read()
    if hasattr(signal,"SIGTERM"):
        signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
    from security_boundary import read_frames,parse_frame
    for line in read_frames(sys.stdin.buffer):
        try:
            if line is None:raise ValueError("frame too large")
            r=reply(parse_frame(line))
        except Exception:r={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}
        if r is not None:
            # MCP is UTF-8 JSON lines, independent of Windows console/code-page
            # and Python's environment-controlled TextIOWrapper encoding.
            sys.stdout.buffer.write(json.dumps(r,ensure_ascii=False).encode("utf-8")+b"\n")
            sys.stdout.buffer.flush()
