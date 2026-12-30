"""Reviewable, finite dataflow. Values are data, never interpreted as expressions."""
from collections import OrderedDict
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import re
import signal
import threading
import time
import subprocess

from ultra.common import Refusal, digest, encode, parse, require
from .catalog import validate, stamp

ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,39}")
TOTAL = 8_000_000
OUTPUT = 4_000_000
LIMIT = 16


def checked_path(path):
    require(type(path) is list and len(path)<=12 and all(
        (type(k) is str and 0<len(k)<=128) or
        (type(k) is int and 0<=k<100_000) for k in path),"invalid field path")


def pick(value,path):
    for k in path:
        require((type(value) is dict and type(k) is str and k in value) or
                (type(value) is list and type(k) is int and 0<=k<len(value)), "output field unavailable")
        value=value[k]
    return value


def refs(v):
    if type(v) is list:
        for child in v:
            yield from refs(child)
    if type(v) is dict:
        if "$from" in v:
            require({"$from","path"}<=set(v)<={"$from","path","each"} and type(v["$from"]) is str, "invalid step reference")
            if "each" in v:
                checked_path(v["each"])
            checked_path(v["path"])
            yield v
        elif "$input" in v:
            require(set(v)=={"$input"} and type(v["$input"]) is str,"invalid input reference")
            yield v
        elif "$literal" in v:
            require(set(v)=={"$literal"},"invalid literal")
        else:
            for child in v.values():
                yield from refs(child)


def resolve(template,inputs,results,limit=524288):
    # Bound each expansion before copying it. A fan-out cannot multiply a large
    # intermediate into an unbounded object even if it passes the frame limit.
    left=limit
    def walk(x):
        nonlocal left
        if type(x) is list:
            return [walk(y) for y in x]
        if type(x) is dict:
            if "$input" in x:
                value=inputs[x["$input"]]
            elif "$from" in x:
                value=pick(results[x["$from"]],x["path"])
                if "each" in x:
                    require(type(value) is list and len(value)<=10000,"expected a bounded array")
                    value=[pick(row,x["each"]) for row in value]
            elif "$literal" in x:
                value=x["$literal"]
            else:
                return {k:walk(v) for k,v in x.items()}
            left-=len(encode(value))
            require(left>=0,"expanded reference budget")
            return deepcopy(value)
        return x
    value=walk(template)
    return parse(encode(value),limit)


def check(condition):
    require(type(condition) is dict and set(condition) in ({"path","equals"},{"path","min","max"},
            {"path","sha256"},{"path","near","tolerance"}), "invalid result check")
    checked_path(condition["path"])
    if "min" in condition:
        require(all(type(condition[k]) in (float,int) for k in ("min","max")) and
                condition["min"]<=condition["max"],"invalid result range")
    if "near" in condition:
        require(type(condition["near"]) is dict and "$from" in condition["near"]
                and type(condition["tolerance"]) in (int,float) and 0<=condition["tolerance"]<=1e6,
                "invalid comparison")
    if "sha256" in condition:
        require(type(condition["sha256"]) is str and re.fullmatch("[0-9a-f]{64}",condition["sha256"]),
                "invalid digest")


def verify(result,conditions,results=None):
    for c in conditions:
        v=pick(result,c["path"])
        if "near" in c:
            ref=c["near"]
            other=pick(results[ref["$from"]],ref["path"])
            ok=type(v) in (float,int) and type(other) in (float,int) and abs(v-other)<=c["tolerance"]
        elif "equals" in c:
            ok=encode(v)==encode(c["equals"])
        elif "sha256" in c:
            ok=digest(v)==c["sha256"]
        else:
            ok=type(v) in (float,int) and c["min"]<=v<=c["max"]
        require(ok,"result check failed")


def compile_flow(catalog,flow):
    require(type(flow) is dict and {"steps","return"}<=set(flow)<={"steps","inputs","return"},
            "expected steps, optional inputs and return")
    steps=flow["steps"]
    inputs=flow.get("inputs",{})
    require(type(steps) is list and 1<=len(steps)<=LIMIT and type(inputs) is dict and
            len(encode(flow))<=500_000, "workflow bounds")
    table={}
    for step in steps:
        require(type(step) is dict and {"id","route","args"}<=set(step)<={"id","route","args","checks"},
                "invalid step fields")
        key,name,args=step["id"],step["route"],step["args"]
        require(type(key) is str and ID.fullmatch(key) and key not in table, "invalid or duplicate step ID")
        require(type(name) is str and name in catalog.entries, "unknown or nonlocal route")
        require(catalog.entries[name]["available"],"missing local runtime")
        require(type(args) is dict and not any(k.startswith("$") for k in args),"invalid step arguments")
        tests=step.get("checks",[])
        require(type(tests) is list and len(tests)<=12,"too many result checks")
        for c in tests:
            check(c)
        table[key]=step

    def deps(template):
        need=set()
        for ref in refs(template):
            if "$input" in ref:
                require(ref["$input"] in inputs,"missing workflow input")
                continue
            k=ref["$from"]
            require(k in table,"missing producer")
            need.add(k)
            path=ref["path"]
            fields=catalog.entries[table[k]["route"]]["outputs"]
            if path and fields:
                require(path[0] in fields,"unknown output field")
        return need

    dependencies={}
    for key,step in table.items():
        args=step["args"]
        schema=catalog.schemas[step["route"]]
        need=deps(args)
        for condition in step.get("checks",[]):
            if "near" in condition:
                require("each" not in condition["near"],"expected a scalar reference")
                need.update(deps(condition["near"]))
        require(set(schema.get("required",[]))<=args.keys(),"missing required arguments")
        require(schema.get("additionalProperties") is not False or
                args.keys()<=schema.get("properties",{}).keys(),"unknown arguments")
        for field,template in args.items():
            target=schema.get("properties",{}).get(field,{})
            if not any("$from" in r for r in refs(template)):
                validate(target,resolve(template,inputs,{}))
            elif type(template) is dict and "$from" in template and len(template["path"])==1:
                entry=catalog.entries[table[template["$from"]]["route"]]
                actual="array" if "each" in template else entry["outputs"].get(template["path"][0],"any")
                expected=target.get("type")
                if actual!="any" and type(expected) is str:
                    require(actual==expected or (actual=="integer" and expected=="number"),
                            "incompatible producer and consumer")
        dependencies[key]=need
    used=deps(flow["return"])
    require(used,"return must select a step result")
    used.update(k for k,s in table.items() if s.get("checks"))
    for _ in table:
        used.update(*(dependencies[key] for key in list(used)))
    # Independent checks may guard the final release of a projected result.
    require(all(k in used or s.get("checks") for k,s in table.items()),"unused step without checks")
    ordered=[]
    done=set()
    while len(done)<len(table):
        ready=[k for k in table if k not in done and dependencies[k]<=done]
        require(ready,"dependency cycle")
        for key in ready:
            step=table[key]
            r=step["route"]
            ordered.append(dict(id=key,route=r,engine=catalog.entries[r]["engine"],
                                depends=sorted(dependencies[key]),checks=len(step.get("checks",[])),
                                runtime_validation=bool(dependencies[key]) or
                                bool(catalog.schemas[r].get("x-runtime-check"))))
            done.add(key)
    return dict(status="PLANNED",steps=ordered,permission="local_compute",executed=0,
                plan_sha256=digest(["pocket.pipeline.v1",catalog.version,flow]),
                inventory_sha256=catalog.version, max_seconds=90,
                note="Structural checks only. Domain constraints and referenced values are validated at execution.")


@contextmanager
def deadline(seconds):
    # Cover blocking workers on POSIX. Elsewhere child processes retain their
    # own timeouts and the end-to-end clock is enforced at step boundaries.
    if (not hasattr(signal,"setitimer") or threading.current_thread() is not threading.main_thread()
            or signal.getitimer(signal.ITIMER_REAL)[0]):
        yield
        return
    def stop(*_):
        raise TimeoutError()
    prior=signal.signal(signal.SIGALRM,stop)
    try:
        signal.setitimer(signal.ITIMER_REAL,seconds)
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,prior)


class Runner:
    """Per-client bounded replay and resumable verified prefixes. Nothing is persisted."""
    def __init__(self,catalog):
        self.catalog=catalog
        self.cache=OrderedDict()

    def plan(self,flow):
        return compile_flow(self.catalog,flow)

    def remember(self,key,record):
        self.cache.pop(key,None)
        record["checksum"]=hashlib.sha256(record["payload"]).hexdigest()
        self.cache[key]=record
        while len(self.cache)>32 or sum(len(r["payload"]) for r in self.cache.values())>16_000_000:
            self.cache.popitem(last=False)

    def run(self,flow,approval,request_id,resume=False):
        require(type(request_id) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",request_id)
                and type(resume) is bool,"invalid request ID or resume flag")
        plan=self.plan(flow)
        require(plan["plan_sha256"]==approval, "plan changed or unapproved")
        require(stamp()==self.catalog.revision, "source changed, restart and replan")
        completed=[]
        results={}
        saved=self.cache.get(request_id)
        if saved:
            require(saved["plan"]==approval,"request ID already used")
            require(hashlib.sha256(saved["payload"]).hexdigest()==saved["checksum"],"cache corruption")
            if saved["done"]:
                return dict(parse(saved["payload"],TOTAL),replayed=True)
            require(resume,"explicit resume required after interruption")
            checkpoint=parse(saved["payload"],TOTAL+100000)
            results,completed=checkpoint["results"],checkpoint["steps"]
            require(all(digest(results[c["id"]])==c["result_sha256"] for c in completed),
                    "checkpoint changed")
        else:
            require(not resume,"checkpoint unavailable, review a fresh request")
        steps={s["id"]:s for s in flow["steps"]}
        start=time.monotonic()
        prefix=len(completed)
        stage="start"
        total=sum(len(encode(v)) for v in results.values())
        try:
            with deadline(plan["max_seconds"]):
                for item in plan["steps"][prefix:]:
                    stage=item["id"]
                    step=steps[stage]
                    args=resolve(step["args"],flow.get("inputs",{}),results)
                    before=digest(args)
                    raw=self.catalog.execute(step["route"],args)
                    require(time.monotonic()-start<plan["max_seconds"],"deadline exceeded")
                    body=encode(raw)
                    result=parse(body,OUTPUT)
                    # Reserve nesting room for receipt, prefix and transport wrappers.
                    parse(encode({"result":{"step":result}}),OUTPUT+100)
                    verify(result,step.get("checks",[]),results)
                    total+=len(body)
                    require(total<=TOTAL,"workflow output budget exceeded")
                    receipt=dict(id=stage,route=step["route"],input_sha256=before,
                                 result_sha256=digest(result),bytes=len(body),checks=item["checks"])
                    results[stage]=result
                    completed.append(receipt)
                stage="return"
                out=resolve(flow["return"],flow.get("inputs",{}),results,OUTPUT)
                response=dict(status="EXECUTED",request_id=request_id,plan_sha256=approval,
                              result=out,result_sha256=digest(out),steps=completed,
                              reused_steps=prefix,replayed=False)
                payload=encode(response)
                require(len(payload)<=TOTAL, "result too large")
                parse(payload,TOTAL)
        except (KeyboardInterrupt, Exception) as exc:
            code=("INTERRUPTED" if isinstance(exc,KeyboardInterrupt) else
                  "TIMEOUT" if isinstance(exc,(TimeoutError,subprocess.TimeoutExpired)) else
                  "STEP_REFUSED")
            prefix_results={c["id"]:results[c["id"]] for c in completed}
            payload=encode(dict(results=prefix_results,steps=completed))
            self.remember(request_id,dict(plan=approval,done=False,payload=payload))
            return dict(status=code,failed_step=stage,verified_prefix=len(completed),steps=completed,
                        request_id=request_id,plan_sha256=approval,
                        recovery="Retry same reviewed request with resume=true in this process or fix inputs and replan with a new ID.")
        self.remember(request_id,dict(plan=approval,done=True,payload=payload))
        return response
