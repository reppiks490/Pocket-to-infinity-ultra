"""Black-box replay over stdio with receipt checks independent of the service."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]


def digest(obj):
    return hashlib.sha256(json.dumps(obj,allow_nan=False,ensure_ascii=False,sort_keys=True,
                                     separators=(",",":")).encode()).hexdigest()


def load(name):
    return json.loads((ROOT/"examples"/f"orbit-{name.replace('_','-')}.json").read_text())


def verify(quick=False):
    assert __debug__, "use standard Python without -O"
    start=time.monotonic()
    seq=0
    calls=0
    rejects=0
    scores={}
    samples={}
    tests={}
    with tempfile.TemporaryDirectory() as h:
        env={"HOME":h,"TMPDIR":h,"LANG":"C.UTF-8","PATH":os.environ["PATH"]}
        cmd=[sys.executable,"-IBS",str(ROOT/"pocket.py"),"pilot"]
        entries=json.loads(subprocess.check_output(cmd+["catalog"],env=env,cwd=h))
        with subprocess.Popen(cmd+["serve"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              env=env,cwd=h) as child:
            def rpc(method,params,notify=False):
                nonlocal seq
                seq+=1
                m=dict(jsonrpc="2.0",method=method,params=params)
                if not notify:
                    m["id"]=seq
                child.stdin.write(json.dumps(m).encode()+b"\n")
                child.stdin.flush()
                if not notify:
                    r=json.loads(child.stdout.readline(10_000_001))
                    assert r["id"]==seq and "result" in r,(seq,method)
                    return r["result"]

            def tool(name,args,bad=False):
                nonlocal calls,rejects
                calls+=1
                r=rpc("tools/call",dict(name=name,arguments=args))
                body=json.loads(r["content"][0]["text"])
                assert r["isError"]==bad,(name,args.get("route"),body.get("reason"),body.get("failed_step"))
                if bad:
                    rejects+=1
                return body

            def run(flow,key):
                request=dict(flow=flow)
                plan=tool("pocket_pipeline",request)
                assert plan["status"]=="PLANNED" and plan["executed"]==0
                request.update(mode="execute",plan_sha256=plan["plan_sha256"],request_id=key,
                               execute_authorized=True)
                done=tool("pocket_pipeline",request)
                assert done["status"]=="EXECUTED" and done["replayed"] is False
                assert done["result_sha256"]==digest(done["result"])
                assert done["plan_sha256"]==request["plan_sha256"]
                assert [s["id"] for s in done["steps"]]==[s["id"] for s in plan["steps"]]
                replay=tool("pocket_pipeline",request)
                assert replay==dict(done,replayed=True)
                return done

            try:
                rpc("initialize",dict(protocolVersion="2025-06-18",capabilities={},
                                     clientInfo=dict(name="offline-qa",version="1")))
                rpc("notifications/initialized",{},True)
                assert set(t["name"] for t in rpc("tools/list",{})["tools"])=={
                    "pocket_contract","pocket_find","pocket_pipeline","pocket_recipe",
                    "pocket_guide","pocket_apply","pocket_result","pocket_forget","pocket_question"}
                assert tool("pocket_find",dict(query="decision.regret"))["matches"][0]["route"]=="decision.regret"
                assert tool("pocket_recipe",dict(recipe="unit_report",inputs={}))["status"]=="NEEDS_INPUT"
                for entry in entries:
                    if not entry.get("on_device") and entry["engine"] not in (("decision","evidence") if quick else
                                                ("decision","evidence","offline","research")):
                        continue
                    n=entry["route"]
                    d=tool("pocket_contract",dict(route=n))
                    assert d["permission"]=="local_compute" and d["available"]
                    f={"steps":[dict(id="x",route=n,args=d["example"])],"return":{"$from":"x","path":[]}}
                    try:
                        row=run(f,n)
                    except Exception as exc:
                        raise AssertionError(n) from exc
                    scores[n]=row["result_sha256"]
                    assert digest(d["example"])==row["steps"][0]["input_sha256"]
                for name,args in load("inputs").items():
                    f=tool("pocket_recipe",dict(recipe=name,inputs=args))
                    row=run(f,name)
                    samples[name]=dict(result=row["result"],result_sha256=row["result_sha256"],
                                       steps=row["steps"])
                for name in ("decision","evidence","forecast","transform","text_inspection","diagram_audit"):
                    row=run(load(name),"demo_"+name)
                    tests[name]=dict(steps=row["steps"],result_sha256=row["result_sha256"])
                f=load("evidence")
                tool("pocket_pipeline",dict(flow=f,mode="execute",request_id="n"),True)
                tool("pocket_pipeline",dict(flow=f,mode="execute",request_id="n",
                     plan_sha256="0"*64,execute_authorized=True),True)
                f["steps"][0]["route"]="not.a.local.tool"
                tool("pocket_pipeline",dict(flow=f),True)
                tool("pocket_contract",dict(route="not.a.local.tool"),True)
                assert rpc("ping",{})=={}
            finally:
                child.stdin.close()
                child.wait(timeout=10)
    assert samples["unit_report"]["result"]["conversion"]["converted"]["display"]=="0.5000"
    assert samples["csv_summary"]["result"]["groups"][1]["sum"]==24
    assert samples["evidence_report"]["result"]["sources"]
    assert '7,900' in samples["evidence_report"]["result"]["html"]
    assert samples["scenario_choice"]["result"]["minimax"]==[1]
    assert abs(samples["forecast_audit"]["result"]["rolling"]["mae"]-1.5467948717948719)<1e-9
    assert samples["typed_table_review"]["result"]["quality"]["valid"] is True
    assert samples["typed_table_review"]["result"]["running"]["table"]["rows"][-1][-1]==4
    review=samples["process_review"]["result"]
    assert review["time"]["wait_seconds"]==review["idle"]["wait_seconds"]==15
    assert review["queue"]["peak"]==3 and review["repair"]["total_cost"]==2
    assert review["first"]["conforming"]==1
    return dict(registered_ids=len(entries),calculation_or_study_examples=len(scores),recipes=len(samples),
                other_examples=len(tests),replayed=len(scores)+len(samples)+len(tests),
                refusals=rejects,mcp_tool_calls=calls,external_calls=0,seconds=round(time.monotonic()-start,3),
                result_digests=scores,recipe_results=samples,examples=tests)


if __name__=="__main__":
    print(json.dumps(verify("--quick" in sys.argv),indent=2,ensure_ascii=False))
