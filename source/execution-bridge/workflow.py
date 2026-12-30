"""Explicit bounded dependency graphs; no arbitrary code or automatic retries.
Checkpoint replay is restricted to built-in deterministic local compute, never external calls.
Caller checkpoints are not authenticated receipts; the prefix is recomputed and compared.
"""
import math,re,time,uuid,json
from pocket_executor import Refused,canonical,digest,now,MAX_INPUT
from analytics import pointer
from workflow_preflight import typed_template,branch_preflight,source_type
MAX_STEPS=128
MAX_FLOW_BYTES=131072
MAX_TOTAL_RESULTS=1_000_000
MAX_OUTPUT_BYTES=16_384
MAX_OUTPUTS=16
SUCCESS_TERMINAL={"EXECUTED","BRANCH_SKIPPED","DEPENDENCY_SKIPPED"}
CHECKPOINT_RUNTIME="portable_python_v1"
class ExpandedArgumentLimit(Refused):pass
class MissingReference(Refused):
    def __init__(self,source,path):
        self.reference={"source_step":source,"path":path}
        super().__init__("Referenced result field is missing")
def scalar(x):
    return x is None or type(x) in (bool,str) or type(x) in (int,float) and math.isfinite(x) and abs(x)<=1e100
def scalar_eq(a,b):
    return scalar(a) and scalar(b) and ((type(a) in (int,float) and type(b) in (int,float) and a==b) or (type(a)==type(b) and a==b))
def run_workflow(executor,steps,mode="plan",controls=None):
    base={"request_id":str(uuid.uuid4()),"route":"workflow","started_at":now(),"production_write_authorized":False,"paid_call_authorized":False,"trading_authorized":False,"mode":mode}
    attempted=False
    try:
        if mode not in ("plan","execute") or not isinstance(steps,list) or not 1<=len(steps)<=MAX_STEPS or len(canonical(steps))>MAX_FLOW_BYTES:raise Refused("invalid workflow bounds")
        controls={} if controls is None else controls
        if not isinstance(controls,dict) or set(controls)-{"max_new_steps","checkpoint","cancel","outputs"} or len(canonical(controls))>65536:raise Refused("invalid workflow controls")
        if mode=="plan" and set(controls)-{"outputs"}:raise Refused("execution controls are execute-only")
        max_new=controls.get("max_new_steps",MAX_STEPS)
        if type(max_new)is not int or not 1<=max_new<=MAX_STEPS or ("cancel" in controls and type(controls["cancel"]) is not bool):raise Refused("invalid workflow controls")
        if controls.get("cancel") and set(controls)!={"cancel"}:raise Refused("cancel must be standalone")
        by={};deps={}
        for s in steps:
            if not isinstance(s,dict) or set(s) not in ({"id","route","arguments"},{"id","route","arguments","when"}) or not isinstance(s["id"],str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}",s["id"]) or s["id"] in by or not isinstance(s["route"],str) or s["route"] not in executor.routes or not isinstance(s["arguments"],dict):raise Refused("invalid step or unbound route")
            by[s["id"]]=s
        def ref(v,d):
            if set(v)!={"$ref","path"} or not isinstance(v["$ref"],str) or v["$ref"] not in by or not isinstance(v["path"],str) or len(v["path"])>512 or (v["path"] and not v["path"].startswith("/")) or re.search(r"~(?![01])",v["path"]):raise Refused("invalid workflow reference")
            source_type(v,by) # reject only a provably impossible path, including untyped consumers
            d.add(v["$ref"])
        def scan(v,d,depth=0):
            if depth>24:raise Refused("workflow nesting bound")
            if isinstance(v,dict):
                if "$ref" in v:ref(v,d)
                else:
                    for x in v.values():scan(x,d,depth+1)
            elif isinstance(v,list):
                for x in v:scan(x,d,depth+1)
        outputs=controls.get("outputs",[])
        if "outputs" in controls:
            if not isinstance(outputs,list) or not 1<=len(outputs)<=MAX_OUTPUTS:raise Refused("invalid named output selectors")
            names=set()
            for field in outputs:
                if not isinstance(field,dict) or set(field)!={"name","step","path"} or not isinstance(field["name"],str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}",field["name"]) or field["name"] in names:raise Refused("invalid named output selector")
                ref({"$ref":field["step"],"path":field["path"]},set())
                names.add(field["name"])
        preflight={"literal_validated":[],"typed_template_deferred":[],"untyped_template_deferred":[]}
        for ident,s in by.items():
            d=set();scan(s["arguments"],d);arg_refs=bool(d)
            if "when" in s:
                w=s["when"]
                if not isinstance(w,dict) or set(w)!={"$ref","path","equals"} or not scalar(w["equals"]):raise Refused("invalid branch condition")
                ref({"$ref":w["$ref"],"path":w["path"]},d);branch_preflight(w,by)
            deps[ident]=d
            # Derived values and branch conditions may flow only to local computation.
            if d and (executor.routes[s["route"]].kind!="local_compute" or s["route"].startswith("pocket.")):raise Refused("derived inputs may only enter local compute routes")
            if not arg_refs:
                if executor.run(s["route"],s["arguments"],"plan")["status"]!="READY_TO_TEST":raise Refused("step validation failed")
                preflight["literal_validated"].append(ident)
            elif typed_template(s["route"],s["arguments"],by):preflight["typed_template_deferred"].append(ident)
            else:preflight["untyped_template_deferred"].append(ident)
        remaining=set(by);order=[];levels=[]
        while remaining:
            ready=[k for k in by if k in remaining and not deps[k]&remaining]
            if not ready:raise Refused("cyclic workflow")
            levels.append(ready);order.extend(ready);remaining.difference_update(ready)
        wf=digest(steps)
        if mode=="plan":return {**base,"status":"WORKFLOW_PLANNED","order":order,"levels":levels,"dependencies":{k:sorted(v) for k,v in deps.items()},"workflow_sha256":wf,"attempted":False,"reference_preflight":preflight,**({"output_plan":outputs} if outputs else {})}
        if controls.get("cancel"):return {**base,"status":"WORKFLOW_CANCELLED","workflow_sha256":wf,"pending":order,"steps":[],"attempted":False}
        checkpoint_mode="max_new_steps" in controls or "checkpoint" in controls
        if checkpoint_mode and any(executor.routes[s["route"]].kind!="local_compute" or s["route"].startswith("pocket.") or executor.routes[s["route"]] is not getattr(executor,"_workflow_builtin_routes",{}).get(s["route"]) for s in steps):raise Refused("checkpoint requires unchanged built-in local compute routes")
        prior=controls.get("checkpoint")
        completed=[]
        if "checkpoint" in controls:
            if not isinstance(prior,dict) or set(prior)!={"runtime","workflow_sha256","completed","checkpoint_sha256"} or prior["runtime"]!=CHECKPOINT_RUNTIME or prior["workflow_sha256"]!=wf or not isinstance(prior["completed"],list):raise Refused("checkpoint identity mismatch")
            body={k:prior[k] for k in ("runtime","workflow_sha256","completed")}
            if digest(body)!=prior["checkpoint_sha256"]:raise Refused("checkpoint hash mismatch")
            completed=prior["completed"]
            if not 1<=len(completed)<len(order):raise Refused("invalid prefix length")
            for i,entry in enumerate(completed):
                if not isinstance(entry,dict) or set(entry)!={"id","status","result_sha256"} or entry["id"]!=order[i] or entry["status"] not in SUCCESS_TERMINAL or (entry["result_sha256"] is not None and (not isinstance(entry["result_sha256"],str) or not re.fullmatch(r"[a-f0-9]{64}",entry["result_sha256"]))):raise Refused("invalid checkpoint prefix")
        results={};total=0;start=time.monotonic()
        def resolve(v,limit=MAX_INPUT):
            # Charge exact compact UTF-8 before copying any derived value. Cache only
            # within this one resolution, so repeated refs cannot inflate allocation
            # or repeatedly serialize the same large producer output.
            charged=0;cache={}
            def charge(n):
                nonlocal charged
                charged+=n
                if charged>limit:raise ExpandedArgumentLimit("Expanded workflow argument exceeds route input bound")
            def visit(x):
                if isinstance(x,dict):
                    if "$ref" in x:
                        k=(x["$ref"],x["path"])
                        if k not in cache:
                            try:cache[k]=canonical(pointer(results[k[0]]["result"],k[1]))
                            except Refused:raise MissingReference(*k) from None
                        raw=cache[k];charge(len(raw));return json.loads(raw)
                    charge(2+max(0,len(x)-1))
                    out={}
                    for k,value in x.items():charge(len(canonical(k))+1);out[k]=visit(value)
                    return out
                if isinstance(x,list):
                    charge(2+max(0,len(x)-1));return [visit(item) for item in x]
                charge(len(canonical(x)));return x
            return visit(v)
        def entry(k,r):return {"id":k,"status":r["status"],"result_sha256":r.get("result_sha256") if r["status"]=="EXECUTED" else None}
        horizon=min(len(order),len(completed)+max_new)
        for i,k in enumerate(order[:horizon]):
            s=by[k]
            w=s.get("when")
            # Guard dependency determines whether argument dependencies are needed.
            # All producers remain explicitly scheduled; only this consumer's
            # branch classification and reference resolution are short-circuited.
            guard_deps=[w["$ref"]] if w is not None else deps[k]
            states=[results[d]["status"] for d in guard_deps]
            if any(st not in SUCCESS_TERMINAL for st in states):r={"status":"DEPENDENCY_FAILED","attempted":False,"blocked_by":sorted(d for d in guard_deps if results[d]["status"] not in SUCCESS_TERMINAL)}
            elif any(st!="EXECUTED" for st in states):r={"status":"DEPENDENCY_SKIPPED","attempted":False}
            elif total>=MAX_TOTAL_RESULTS or time.monotonic()-start>60:r={"status":"WORKFLOW_LIMIT","attempted":False}
            else:
                try:
                    if w is not None:
                        value=resolve({"$ref":w["$ref"],"path":w["path"]})
                        if not scalar(value):raise Refused("branch comparison requires scalar")
                        condition=scalar_eq(value,w["equals"])
                    else:condition=True
                    if not condition:r={"status":"BRANCH_SKIPPED","attempted":False}
                    else:
                        data_states=[results[d]["status"] for d in deps[k]]
                        if any(st not in SUCCESS_TERMINAL for st in data_states):r={"status":"DEPENDENCY_FAILED","attempted":False,"blocked_by":sorted(d for d in deps[k] if results[d]["status"] not in SUCCESS_TERMINAL)}
                        elif any(st!="EXECUTED" for st in data_states):r={"status":"DEPENDENCY_SKIPPED","attempted":False}
                        else:
                            overhead=len(canonical({"operation":"execute","route":s["route"],"arguments":{}}))-2
                            r=executor.run(s["route"],resolve(s["arguments"],MAX_INPUT-overhead),"execute")
                except ExpandedArgumentLimit:r={"status":"WORKFLOW_LIMIT","attempted":False,"detail":"Expanded workflow argument exceeds route input bound"}
                except MissingReference as err:r={"status":"REFERENCE_FAILED","attempted":False,"detail":str(err),"reference":err.reference}
                except Refused:r={"status":"REFERENCE_FAILED","attempted":False}
            attempted=attempted or r.get("attempted",False)
            total+=len(canonical(r))
            # Only a completed result can be withheld. Preserve budget, dependency
            # and reference failures exactly; they have no result to discard.
            if total>MAX_TOTAL_RESULTS and r.get("status")=="EXECUTED" and "result" in r:
                r={k:v for k,v in r.items() if k!="result"};r["status"]="WORKFLOW_RESULT_LIMIT"
            if i<len(completed) and completed[i]!=entry(k,r):raise Refused("checkpoint deterministic prefix mismatch")
            results[k]=r
        ordered=[{"id":k,"receipt":results[k]} for k in order[:horizon]]
        pending=order[horizon:]
        clean=all(x["status"] in SUCCESS_TERMINAL for x in results.values())
        status="WORKFLOW_PARTIAL" if not clean else "WORKFLOW_PAUSED" if pending else "WORKFLOW_EXECUTED"
        out={**base,"status":status,"workflow_sha256":wf,"input_sha256":wf,"result_sha256":digest(ordered),"attempted":attempted,"finished_at":now(),"duration_ms":round((time.monotonic()-start)*1000),"evidence_grade":"mixed_step_receipts","steps":ordered,"pending":pending,"replayed_steps":len(completed)}
        if outputs:
            # Presentation-only extraction: no new tool, permission or dependency.
            # Charge values before copying and preserve actual step receipts unchanged.
            selected=[];used=0
            for field in outputs:
                one=dict(field);r=results.get(field["step"])
                if r is None:one["status"]="PENDING"
                elif r["status"]!="EXECUTED":one.update(status="STEP_UNAVAILABLE",step_status=r["status"])
                else:
                    try:
                        raw=canonical(pointer(r["result"],field["path"]))
                        if used+len(raw)>MAX_OUTPUT_BYTES:one["status"]="OUTPUT_LIMIT"
                        else:used+=len(raw);one.update(status="AVAILABLE",value=json.loads(raw))
                    except (Refused,KeyError,ValueError,TypeError,OverflowError,RecursionError):one["status"]="REFERENCE_FAILED"
                selected.append(one)
            out["outputs"]=selected;out["output_value_bytes"]=used
            # Calculation completion is distinct from requested deliverables.
            # Keep the original workflow status and expose named-output coverage.
            available=sum(x["status"]=="AVAILABLE" for x in selected)
            waiting=sum(x["status"]=="PENDING" for x in selected)
            unavailable=len(selected)-available-waiting
            out["output_summary"]={"total":len(selected),"available":available,"pending":waiting,"unavailable":unavailable}
            out["output_status"]=("OUTPUTS_COMPLETE" if available==len(selected) else
                                  "OUTPUTS_PENDING" if waiting and not unavailable else
                                  "OUTPUTS_PARTIAL" if available or waiting else "OUTPUTS_UNAVAILABLE")
        if pending and clean:
            body={"runtime":CHECKPOINT_RUNTIME,"workflow_sha256":wf,"completed":[entry(k,results[k]) for k in order[:horizon]]}
            out["checkpoint"]={**body,"checkpoint_sha256":digest(body)}
        return out
    except (Refused,ValueError,TypeError,KeyError,RecursionError,OverflowError):return {**base,"status":"REFUSED","attempted":attempted,"detail":"Invalid workflow, unavailable route, invalid inputs, checkpoint or dependency graph"}
