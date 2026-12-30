"""Local-only router and MCP stdio facade. No connector or registry dispatch."""
from collections import OrderedDict
import re
import sys

from . import research as lab
from .common import Refusal, digest, encode, parse, require

STUDY = "study.forecast_review"
STUDY_DESC = dict(route=STUDY, kind="workflow", permission="offline_research",
    description="Compare forecast models with delayed feedback, revision bias and a multiple-model uncertainty check.",
    input_schema=lab.obj(first=lab.SERIES, final=lab.SERIES, baseline=lab.SERIES, predictions=lab.array(lab.SERIES,2,15),
                         delay=lab.integer(1,1024), rate=dict(type="number", minimum=1e-8, maximum=100), **lab.RESAMPLE),
    example_arguments=dict(first=lab.SAMPLE["actual"], final=[3,5,6,6,3,4,4,7], baseline=[1,2,4,6,4,3,2,4],
                           predictions=lab.SAMPLE["predictions"], delay=2, rate=.5, **lab.BOOT),
    outputs=["weights_at_end", "mae_first", "revision", "uncertainty", "selection", "steps"])


def study(args, mode):
    """Feedback uses only first releases. Independent final target is held out until evaluation."""
    lab.validate(STUDY_DESC["input_schema"], args)
    baseline, panels, first, final = (args[k] for k in ("baseline","predictions","first","final"))
    lab.aligned(baseline, first, final, *panels)
    sampling = {k:args[k] for k in lab.RESAMPLE}
    lab.budget(len(first), len(panels)+1, args["block"], args["draws"])
    lab.require(args["delay"] < len(first), "delay exceeds history")
    ids = ["research."+s for s in ("delayed_pool","revision_impact","block_gain","reality_check")]
    plan = dict(route=STUDY, mode=mode, trading_authorized=False, production_write_authorized=False,
                paid_call_authorized=False, input_sha256=digest(args), contract_sha256=digest(STUDY_DESC),
                steps=ids, attempted=False, status="READY_TO_TEST")
    if mode == "plan":
        return plan
    steps = []
    def call(inputs):
        rid = ids[len(steps)]
        r = lab.run(rid, inputs, "execute")
        require(r["result_sha256"] == digest(r["result"]) and r["input_sha256"] == digest(inputs),
                "inconsistent step receipt")
        steps.append(dict(route=rid, result_sha256=r["result_sha256"], input_sha256=r["input_sha256"]))
        return r["result"]
    pool = call(dict(actual=first, predictions=panels, delay=args["delay"], rate=args["rate"]))
    candidate = pool["pooled"]
    effect = call(dict(first=first, final=final, baseline=baseline, candidate=candidate))
    interval = call(dict(actual=final, baseline=baseline, candidate=candidate, **sampling))
    # Include the adaptive ensemble in the family tested for selection bias.
    selection = call(dict(actual=final, baseline=baseline, predictions=panels+[candidate], **sampling))
    require(effect["final_gain"] == interval["mae_gain"] == selection["gains"][-1] and
            all(abs(sum(w)-1)<1e-10 for w in pool["weights"]), "inconsistent model comparison")
    result = dict(weights_at_end=pool["weights"][-1], mae_first=pool["mae"], revision=effect,
                  uncertainty=interval, selection=selection, steps=steps)
    return dict(plan, status="EXECUTED", attempted=True, result=result, result_sha256=digest(result))


def tokens(s):
    return set(re.findall(r"[a-z0-9]+",s.casefold()))


def ranked(entries, query, limit=10, *, maximum=100):
    require(isinstance(query,str) and 0 < len(query) <= 256 and tokens(query), "empty or invalid query")
    require(type(limit) is int and 1 <= limit <= maximum, "limit outside supported range")
    q = tokens(query)
    found = []
    for d in entries:
        name = d["route"]
        body = tokens(d["description"])
        head = tokens(name)
        fields = tokens(" ".join((d.get("input_schema") or {}).get("properties",{})))
        hits = q & (body|head|fields)
        if hits:
            score = (10000*(name.casefold()==query.casefold())+20*len(hits)
                     +5*len(q&head)+2*len(q&fields)+len(q&body))
            found.append((score, name, dict(route=name, description=d["description"],
                           kind=d["kind"], matches=sorted(hits), can_execute=d["kind"]!="public_read")))
    return [r for _,_,r in sorted(found, key=lambda x:(-x[0],x[1]))[:limit]]


class Runtime:
    def __init__(self, portable=None):
        self.app = portable
        self.catalog = {name:d for name,(d,_) in lab.ROUTES.items()}
        self.catalog[STUDY] = STUDY_DESC
        if portable:
            require(not self.catalog.keys() & portable.routes.keys(), "route collision")
            self.catalog.update(portable.routes)
        self.replays = OrderedDict()
        self.cache_bytes = 0

    def counts(self):
        return dict(builtin_local=len(lab.ROUTES), workflows=1,
                    attached_local=sum(r["kind"]=="local_compute" for r in self.catalog.values())-len(lab.ROUTES),
                    attached_plan_only=sum(r["kind"]=="public_read" for r in self.catalog.values()))

    def discover(self, query=None, route=None, limit=10):
        require((query is None) != (route is None), "choose query or route")
        if route is not None:
            require(isinstance(route,str) and route in self.catalog, "route unavailable")
            d = self.catalog[route]
            return dict(d, can_execute=d["kind"]!="public_read")
        return {"matches":ranked(self.catalog.values(),query,limit)}

    def call(self, route, arguments, mode):
        require(isinstance(route,str) and route in self.catalog, "route unavailable")
        require(isinstance(arguments,dict) and mode in ("plan","execute"), "invalid route request")
        if route == STUDY:
            r = study(arguments,mode)
        elif route in lab.ROUTES:
            r = lab.run(route,arguments,mode)
        else:
            r = self.app.batch([(route,arguments,mode)])[0]
        if r["status"] in ("READY_TO_TEST","EXECUTED"):
            r["plan_sha256"] = digest([self.catalog[route],arguments,r["input_sha256"]])
        return r

    def tool(self, name, args):
        require(isinstance(args,dict), "expected object")
        if name=="pocket_discover":
            require(set(args)<={"query","route","limit"}, "invalid discovery request")
            return self.discover(**args)
        require(name=="pocket_research", "unknown tool")
        fields = {"route","arguments"}
        require(fields <= args.keys(), "route and arguments required")
        mode = args.get("mode","plan")
        fields.add("mode")
        if mode=="plan":
            require(args.keys()<=fields, "invalid planning fields")
            return self.call(args["route"],args["arguments"],mode)
        require(mode=="execute" and set(args)==fields|{"plan_sha256","request_id","execute_authorized"}
                and args["execute_authorized"] is True, "reviewed plan and explicit execution required")
        key = args["request_id"]
        require(isinstance(key,str) and re.fullmatch(r"[\w.-]{1,96}",key), "invalid request ID")
        stamp = digest(args)
        if key in self.replays:
            previous, result = self.replays[key]
            require(stamp == previous, "request ID already used with other inputs")
            return dict(parse(result,4_000_000),replayed=True)
        plan = self.call(args["route"],args["arguments"],"plan")
        require(plan.get("status")=="READY_TO_TEST" and args["plan_sha256"] == plan["plan_sha256"],
                "plan mismatch or refused input")
        r = self.call(args["route"],args["arguments"],"execute")
        if r["status"] == "EXECUTED":
            require(r["plan_sha256"]==plan["plan_sha256"] and r["result_sha256"]==digest(r["result"]),
                    "plan or result changed")
        raw = encode(r)
        require(len(raw) <= 4_000_000, "response exceeds replay budget")
        while self.replays and (len(self.replays) >= 64 or self.cache_bytes+len(raw)>8_000_000):
            self.cache_bytes -= len(self.replays.popitem(last=False)[1][1])
        self.cache_bytes += len(raw)
        self.replays[key] = stamp,raw
        return dict(r,replayed=False)


TEXT = {"type":"string"}
TOOLS = [
    dict(name="pocket_discover", description="Find offline tools by query, or inspect one route's inputs and example.",
         inputSchema=dict(type="object", additionalProperties=False,
                          properties=dict(query=TEXT, route=TEXT, limit=lab.integer(1,100)),
                          oneOf=[dict(required=["query"]),dict(required=["route"])])),
    dict(name="pocket_research",description="Plan by default. Execute local work with the reviewed plan hash, request ID and explicit authorization. No orders or external calls.",
         inputSchema=dict(type="object",required=["route","arguments"],additionalProperties=False,
                          properties=dict(route=TEXT, arguments={"type":"object"}, mode={"type":"string","enum":["plan","execute"]},
                                          plan_sha256=TEXT, request_id=TEXT, execute_authorized={"type":"boolean"})))
]


def serve(runtime, source=None, sink=None):
    source, sink = source or sys.stdin.buffer, sink or sys.stdout.buffer
    tools=getattr(runtime,"tools",TOOLS)
    initialized = ready = False
    while True:
        raw = source.readline(524289)
        if not raw:
            return
        rid = None
        code, message = -32700, "Invalid JSON"
        try:
            if len(raw)>524288:
                while raw and not raw.endswith(b"\n"):
                    raw = source.readline(524289)
                raise Refusal("frame too long")
            item = parse(raw)
            code, message = -32600, "Invalid Request"
            require(type(item) is dict and item.get("jsonrpc")=="2.0" and type(item.get("method")) is str)
            method = item["method"]
            if "id" not in item:
                if initialized and method=="notifications/initialized":
                    ready = True
                continue
            require(type(item["id"]) in (str,int))
            rid = item["id"]
            p = item.get("params",{})
            code, message = -32602,"Invalid parameters"
            require(type(p) is dict)
            if method=="initialize" and not initialized:
                version = p.get("protocolVersion")
                if version not in ("2025-03-26","2025-06-18","2025-11-25"):
                    version = "2025-11-25"
                payload = dict(protocolVersion=version, capabilities=dict(tools=dict(listChanged=False)),
                               serverInfo=dict(name="pocket-ultra",version="1.0"))
                initialized = True
            elif method=="ping":
                payload = {}
            elif not ready:
                code, message = -32002, "Initialize first"
                raise Refusal()
            elif method=="tools/list":
                payload = dict(tools=tools)
            elif method=="tools/call":
                require(p.get("name") in [t["name"] for t in tools])
                try:
                    out = runtime.tool(p["name"],p.get("arguments",{}))
                except Refusal as exc:
                    out = dict(status="REFUSED", reason=str(exc))
                except (ValueError,TypeError,OSError,OverflowError,RuntimeError):
                    out = dict(status="REFUSED", reason="invalid input or unavailable runtime")
                payload = dict(isError=out.get("status") in ("REFUSED","UNBOUND","PROVIDER_FAILED","STEP_REFUSED","INTERRUPTED","TIMEOUT"),
                               content=[dict(type="text",text=encode(out).decode())])
            else:
                code,message = -32601,"Method not found"
                raise Refusal()
            reply = dict(jsonrpc="2.0",id=rid,result=payload)
        except (Refusal, ValueError, TypeError):
            reply = dict(jsonrpc="2.0",id=rid,error=dict(code=code,message=message))
        sink.write(encode(reply)+b"\n")
        sink.flush()
