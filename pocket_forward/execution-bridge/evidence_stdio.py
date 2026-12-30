"""Opt-in local MCP entrypoint with strict redacted typed evidence. No hosting changes."""
import argparse,json,sys
from pathlib import Path
from evidence_manifest import EvidenceLedger,runtime_identity,Refused
import mcp_stdio
from security_boundary import read_frames,parse_frame

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--evidence-log",required=True)
    p.add_argument("--expected-head",help="Optional separately pinned previous ledger head; checked before capture")
    p.add_argument("--bundled-catalog")
    p.add_argument("--fixture",action="store_true",help="Tag all captured results as fixture evidence")
    cli=p.parse_args()
    root=Path(__file__).resolve().parent
    identity=runtime_identity(root,cli.bundled_catalog)
    ledger=EvidenceLedger(Path(cli.evidence_log),identity)
    def check_runtime():
        if runtime_identity(root,cli.bundled_catalog)!=identity:raise Refused("Runtime source changed; start a new ledger")
    head=ledger.read(cli.expected_head)["head"]
    if ledger.lock.exists():raise SystemExit("Evidence ledger lock present; inspect prior owner before recovery")
    if cli.bundled_catalog:
        from offline_catalog import Catalog
        catalog=Catalog(cli.bundled_catalog)
        mcp_stdio.e.routes.update(catalog.routes())
        mcp_stdio.e.skill_inventory=catalog.groups["skill"]
    for line in read_frames(sys.stdin.buffer):
        try:
            if line is None:raise ValueError("frame too large")
            req=parse_frame(line)
        except (ValueError,UnicodeError,RecursionError,OverflowError):req=None
        if req is None:
            print(json.dumps({"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}),flush=True)
            continue
        is_execute=isinstance(req,dict) and req.get("method")=="tools/call" and isinstance(req.get("params"),dict) and req["params"].get("name") in ("pocket_execute","pocket_task")
        if is_execute:
            # Don't dispatch a new tool against known-corrupt/out-of-date evidence.
            try:
                check_runtime()
                ledger.read(head)
                if ledger.lock.exists():raise Refused("Busy evidence ledger")
            except (Refused,OSError,ValueError,TypeError):
                print(json.dumps({"jsonrpc":"2.0","id":req.get("id"),"error":{"code":-32001,"message":"Evidence ledger unavailable; no operation dispatched"}}),flush=True)
                continue
        task_flows=[]
        reply=mcp_stdio.reply(req,task_flows=task_flows)
        if reply is None:continue
        if is_execute and "result" in reply and (req["params"]["name"]=="pocket_execute" or task_flows):
            try:
                content=reply["result"]["content"][0]
                result=json.loads(content["text"])
                try:
                    check_runtime()
                    head=ledger.append(task_flows[0] if task_flows else result,"fixture" if cli.fixture else "runtime",head)
                    result["evidence_head_sha256"]=head
                    result["evidence_status"]="RECORDED"
                except (Refused,ValueError,OSError,TypeError,RecursionError):
                    # Never suggest rerunning an invocation whose receipt wasn't saved.
                    result["evidence_status"]="JOURNAL_FAILED_DO_NOT_REEXECUTE"
                content["text"]=json.dumps(result,ensure_ascii=True,allow_nan=False)
            except (KeyError,ValueError,TypeError):
                reply["result"]["evidence_status"]="JOURNAL_FAILED_DO_NOT_REEXECUTE"
        print(json.dumps(reply,ensure_ascii=True,allow_nan=False),flush=True)
if __name__=="__main__":main()
