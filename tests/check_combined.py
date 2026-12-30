"""Replay every built-in operation over one isolated Pocket research stdio process."""
from pathlib import Path
import json
import sys
import subprocess
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ultra.combined import Combined
from ultra.common import require, digest, encode, parse


def check():
    inventory=Combined()
    require(len(inventory.bundles)==83,"full check requires Node 22+")
    seq=0
    start=time.monotonic()
    results={}
    with subprocess.Popen([sys.executable,"-IBS",str(ROOT/"pocket.py"),"serve"],
                          cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
        def rpc(method,params,notify=False):
            nonlocal seq
            seq+=1
            request=dict(jsonrpc="2.0",method=method,params=params)
            if not notify:
                request["id"]=seq
            child.stdin.write(encode(request)+b"\n")
            child.stdin.flush()
            if not notify:
                r=parse(child.stdout.readline(10_000_001),10_000_000)
                require(r["id"]==seq,"reply order")
                return r["result"]
        def call(name,args):
            r=rpc("tools/call",dict(name=name,arguments=args))
            require(not r["isError"],"refused "+args["route"])
            return parse(r["content"][0]["text"],4_000_000)
        try:
            rpc("initialize",dict(protocolVersion="2025-06-18",capabilities={},clientInfo=dict(name="sweep",version="1")))
            rpc("notifications/initialized",{},True)
            for name in sorted(inventory.catalog):
                contract=call("pocket_discover",dict(route=name))
                req=dict(route=name,arguments=contract["example_arguments"])
                plan=call("pocket_research",req)
                require(plan["attempted"] is False)
                go=dict(req,mode="execute",request_id=name,plan_sha256=plan["plan_sha256"],execute_authorized=True)
                out=call("pocket_research",go)
                replay=call("pocket_research",go)
                require(out["status"]=="EXECUTED" and not out["replayed"] and replay["replayed"])
                require(replay["result_sha256"]==out["result_sha256"]==digest(out["result"]))
                results[name]=out["result_sha256"]
            child.stdin.close()
            require(child.wait(timeout=10)==0)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
    return dict(calculation_ids=len(results)-1,workflow_ids=1,duplicate_replays=len(results),
                seconds=round(time.monotonic()-start,3),result_hashes=results)

if __name__=="__main__":
    print(json.dumps(check(),indent=2))
