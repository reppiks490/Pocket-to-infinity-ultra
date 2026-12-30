"""Network-free client measurements against an actual Pocket stdio subprocess."""
import copy
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ultra.common import digest,encode,parse,require,Refusal
from orbit.recipes import prepare
from orbit.flow import pick
from orbit_cpu.client import Pilot


def fixtures():
    samples=json.loads((ROOT/"examples/orbit-inputs.json").read_bytes())
    cases=copy.deepcopy(samples["process_review"])
    rows=cases["table"]["rows"]=[]
    for i in range(250):
        ticket=f'案件 {i:03d} “î”🛠'
        for j,activity in enumerate(("Open","Review","Review","Close")):
            t=2*i+2*j
            rows.append([ticket,activity,t,t+1,"工房 "+str(i%5)])
    yield ("process_review","Audit deviations and repair the process log",cases,["queue","peak"],4)
    dataset=next(d for d in json.loads((ROOT/"orbit/reference/nist-measurements.json").read_bytes())
                 if d["id"]=="Gauss3")
    science=dict(samples["nonlinear_response"],x=dataset["x"],y=dataset["y"],family=dataset["family"],
                 initial=dataset["starts"][-1],levels=dataset["x"][:40])
    yield ("nonlinear_response","Fit a nonlinear response curve to the Gaussian peaks",science,["fit","df"],
           len(science["x"])-len(science["initial"]))


def refused(pilot,name,args):
    result=pilot.call(name,args,allow_error=True)
    require(result["status"]=="REFUSED","A mandatory refusal did not occur.")


def measure(pilot,index,case):
    recipe,task,inputs,path,expected=case
    flow=prepare(recipe,inputs)
    # Give both modes exactly the same calculation and compare everything
    # they return, including escaping, envelopes, plan and selected field.
    before=(pilot.sent,pilot.received)
    t=time.monotonic()
    plan=pilot.call("pocket_pipeline",dict(flow=flow))
    base=dict(plan_sha256=plan["plan_sha256"],execute_authorized=True)
    full=pilot.call("pocket_pipeline",dict(base,flow=flow,mode="execute",request_id=f"plain{index}"))
    ms_full=round((time.monotonic()-t)*1000,3)
    require(full["status"]=="EXECUTED" and not full["replayed"])
    require(pick(full["result"],path)==expected and digest(full["result"])==full["result_sha256"])
    plain=(pilot.sent-before[0],pilot.received-before[1])
    # Clear the full record before the second execution.
    require(pilot.forget(plan)["records_removed"]==1)
    before=(pilot.sent,pilot.received)
    t=time.monotonic()
    guide=pilot.call("pocket_guide",dict(task=task,inputs=inputs,budget=2048))
    require(guide["status"]=="PLANNED" and not guide["executed"] and guide["focus"]=="recipe."+recipe)
    require(guide["plan_sha256"]==base["plan_sha256"])
    deploy=dict(base,request_id=f"short{index}",budget=2048)
    concise=pilot.call("pocket_apply",deploy)
    require(concise["status"]=="EXECUTED" and not concise["replayed"])
    require(concise["result_sha256"]==full["result_sha256"] and len(encode(concise))<=2048)
    handle=dict(request_id=deploy["request_id"],result_sha256=concise["result_sha256"])
    node=pilot.call("pocket_result",dict(handle,path=path,budget=1024))
    ms_guide=round((time.monotonic()-t)*1000,3)
    narrow=(pilot.sent-before[0],pilot.received-before[1])
    require(node["status"]=="READ" and node["value"]==expected and digest(node["value"])==node["node_sha256"])
    require(narrow[1]<plain[1] and narrow[0]<plain[0])
    # A failed assertion can never be treated as an approved result.
    checks=[dict(path=path,equals=expected),dict(path=path,equals=expected+1)]
    validated=pilot.call("pocket_result",dict(handle,mode="check",checks=checks,budget=1024))
    require(not validated["passed"] and validated["failed"]==[1])
    receipt=pilot.call("pocket_result",dict(handle,mode="receipt",budget=8192))
    require(receipt["steps"]==full["steps"] and "result" not in receipt)
    repeated=pilot.call("pocket_apply",deploy)
    require(repeated["replayed"] and repeated["result_sha256"]==handle["result_sha256"])
    refused(pilot,"pocket_apply",dict(deploy,execute_authorized=1))
    refused(pilot,"pocket_apply",dict(deploy,plan_sha256="0"*64))
    refused(pilot,"pocket_result",dict(handle,result_sha256="0"*64))
    refused(pilot,"pocket_result",dict(handle,path=["unknown_path"]))
    # Reassemble the full Unicode result byte-for-byte in separate small frames.
    chunks=[]
    offset=0
    while offset is not None:
        page=pilot.call("pocket_result",dict(handle,mode="page",offset=offset,budget=4096))
        require(page["status"]=="PAGE" and page["offset"]==offset and len(encode(page))<=4096)
        chunk=page["json_utf8"].encode()
        require(page["next_byte"] in (None,offset+len(chunk)) and chunk)
        require(page["node_sha256"]==handle["result_sha256"] and len(chunks)<300)
        chunks.append(chunk)
        offset=page["next_byte"]
    raw=b"".join(chunks)
    require(raw==encode(full["result"]) and digest(parse(raw,4_000_000))==handle["result_sha256"])
    continuation=next((i for i,b in enumerate(raw) if b&192==128),None)
    if continuation is not None:
        refused(pilot,"pocket_result",dict(handle,mode="page",offset=continuation))
    deleted=pilot.forget(guide)
    require(deleted==dict(status="FORGOTTEN",proposal_removed=True,records_removed=1))
    refused(pilot,"pocket_apply",deploy)
    refused(pilot,"pocket_result",dict(handle,path=path))
    return dict(recipe=recipe,steps=len(receipt["steps"]),inputs_sha256=digest(inputs),
        exact_result_sha256=handle["result_sha256"],exact_result_bytes=len(raw),
        selected_path=path,selected_value=expected,full_request_bytes=plain[0],guided_request_bytes=narrow[0],
        full_reply_bytes=plain[1],guided_reply_bytes=narrow[1],
        reply_savings_percent=round((1-narrow[1]/plain[1])*100,2),
        full_ms=ms_full,guided_ms=ms_guide,complete_result_pages=len(chunks),lossless_recovery=True,
        multibyte_boundary_test=continuation is not None,duplicate_replayed=True,wrong_assertion_detected=True,
        stale_digest_rejected=True,unapproved_rejected=True,forgotten=True)


def failure_controls(pilot):
    blocked=pilot.call("pocket_guide",dict(task="Email the full report and upload the audit"))
    require(blocked["status"]=="EXTERNAL_ACTION" and not blocked["executed"])
    a=json.loads((ROOT/"examples/orbit-cpu-benchmark.json").read_bytes())[0]["request"]
    p=pilot.review(a)
    try:
        pilot.compute(dict(a,path=["permutations_exact"]),p["review_sha256"],"different")
    except Refusal:
        pass
    else:
        raise ValueError("Numeric selection was not bound to the approval.")
    checked=pilot.compute(a,p["review_sha256"],"one-use")
    require(checked["value"]=="10")
    second=pilot.review(dict(a,inputs=dict(n=6,k=2)))
    refused(pilot,"pocket_apply",dict(plan_sha256=second["plan_sha256"],
            request_id="one-use",execute_authorized=True))
    # An invalid event gets through structural planning but fails domain checks.
    _,q,data,_,_=next(fixtures())
    data["table"]["rows"][0][3]=-1
    plan=pilot.call("pocket_guide",dict(task=q,inputs=data))
    require(plan["status"]=="PLANNED")
    args=dict(plan_sha256=plan["plan_sha256"],request_id="bad-event",execute_authorized=True,budget=1024)
    bad=pilot.call("pocket_apply",args,allow_error=True)
    require(bad["status"]=="STEP_REFUSED" and bad["verified_prefix"]==0 and "result" not in bad)
    refused(pilot,"pocket_apply",args)
    retry=pilot.call("pocket_apply",dict(args,resume=True),allow_error=True)
    require(retry["status"]=="STEP_REFUSED" and retry["verified_prefix"]==0)
    require(pilot.forget(plan)["records_removed"]==1)
    return dict(external_action_blocked=True,changed_path_blocked=True,request_id_collision_blocked=True,
                invalid_domain_stopped_before_result=True,explicit_resume_required=True)


if __name__=="__main__":
    with Pilot() as pilot:
        measurements=[measure(pilot,i,f) for i,f in enumerate(fixtures())]
        controls=failure_controls(pilot)
    print(json.dumps(dict(transport="MCP 2025-06-18, local stdio",network_calls=0,
          comparison="Same approved plan and result hash. Full plan plus execution compared with guide, apply and one selected field. Includes JSON-RPC framing. Excludes handshake and separate recovery tests. Timings are single-run observations.",
          cases=measurements,controls=controls),indent=2))
