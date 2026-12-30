"""Small-context CLI and MCP entry point for local-only pipelines."""
import sys
from pathlib import Path

from ultra.common import bounded_file, encode, parse, require
from ultra import runtime
from .catalog import Catalog, ROOT
from .flow import Runner
from .search import search
from .recipes import RECIPES, recipes, prepare
from . import labs


def configure(sub):
    pilot=sub.add_parser("pilot",help="Search and compose reviewed local calculation packs",allow_abbrev=False)
    commands=pilot.add_subparsers(dest="operation",required=True)
    for name in ("counts","catalog","serve","atlas"):
        commands.add_parser(name)
    commands.add_parser("recipes")
    prep=commands.add_parser("prepare")
    prep.add_argument("recipe")
    prep.add_argument("inputs",help="JSON inputs or - for stdin")
    find=commands.add_parser("find")
    find.add_argument("query")
    find.add_argument("--limit",type=int,default=8)
    commands.add_parser("describe").add_argument("route")
    commands.add_parser("parts").add_argument("--parts-dir",type=Path)
    for name in ("plan","run"):
        p=commands.add_parser(name,allow_abbrev=False)
        p.add_argument("flow",help="JSON workflow or - for stdin")
        if name=="run":
            p.add_argument("--approve",required=True,help="SHA-256 returned by plan")
            p.add_argument("--request-id",default="cli")


def descriptor(name,description,required,**fields):
    return dict(name=name,description=description,inputSchema=dict(type="object",properties=fields,
                required=list(required),additionalProperties=False))


S={"type":"string"}
B={"type":"boolean"}
TOOLS=[
    descriptor("pocket_recipe","List templates with no arguments or bind named inputs for a reviewable workflow. Missing values are returned explicitly.",
               [],recipe=S,inputs=dict(type="object")),
    descriptor("pocket_find","Rank a short list of local operations. No execution.",["query"],
               query=S,limit=dict(type="integer",minimum=1,maximum=30)),
    descriptor("pocket_contract","Inspect input types and examples for an exact route.",["route"],route=S),
    descriptor("pocket_pipeline","Plan first. After review, run the same flow with its plan SHA, request ID and explicit permission. Reuse a verified prefix with resume=true only after interruption.",
               ["flow"],flow=dict(type="object",required=["steps","return"],
               properties=dict(steps=dict(type="array",minItems=1,maxItems=16,items=dict(type="object",
               required=["id","route","args"],properties=dict(id=S,route=S,args=dict(type="object",
               description='Use {"$from":"step","path":["key",0]} or {"$input":"name"} to pass data.'),
               checks=dict(type="array",items=dict(type="object"))))),inputs=dict(type="object"),
               **{"return":{"description":"A template selecting at least one step output."}})),
               mode=dict(type="string",enum=["plan","execute"]),request_id=S,plan_sha256=S,
               execute_authorized=B,resume=B)
]


class Service:
    tools=TOOLS
    def __init__(self,catalog):
        self.catalog=catalog
        self.runner=Runner(catalog)

    def find(self,query,limit=8):
        candidates=search(list(self.catalog.entries.values()),query,limit)
        return dict(status="CANDIDATES" if candidates else "NO_MATCH",matches=candidates,
                    next="Inspect a contract before planning." if candidates else "Supply a more specific task and the available input fields.")

    def tool(self,name,args):
        require(type(args) is dict,"object required")
        if name=="pocket_recipe":
            if not args:
                return dict(recipes=recipes())
            require({"recipe"}<=args.keys()<={"recipe","inputs"})
            return prepare(args["recipe"],args.get("inputs",{}))
        if name=="pocket_find":
            require({"query"}<=args.keys()<={"query","limit"})
            return self.find(**args)
        if name=="pocket_contract":
            require(set(args)=={"route"})
            return self.catalog.describe(args["route"])
        require(name=="pocket_pipeline" and "flow" in args)
        if args.get("mode","plan")=="plan":
            require(set(args)<={"mode","flow"})
            return self.runner.plan(args["flow"])
        fields={"flow","mode","plan_sha256","request_id","execute_authorized"}
        require(fields<=set(args)<=fields|{"resume"} and args["mode"]=="execute"
                and args["execute_authorized"] is True,"explicit authorization required")
        return self.runner.run(args["flow"],args["plan_sha256"],args["request_id"],args.get("resume",False))


def atlas(catalog):
    rows=[]
    for key,entry in catalog.entries.items():
        row=dict(entry)
        if key in catalog.samples and not row["outputs"]:
            row["outputs"]=catalog.samples[key]
        if key in catalog.examples and len(encode(catalog.examples[key]))<=16000:
            row["example"]=catalog.examples[key]
        rows.append(row)
    # Never include executable markup from an operation label or example.
    data=encode(rows).decode().replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
    page=bounded_file(ROOT/"orbit"/"atlas.html",200000).decode()
    require(page.count("__POCKET_ENTRIES__")==1)
    device_recipes={}
    for name in ("process_review","process_observe","calibration_curve","calibration_unknown","nonlinear_response"):
        stages,outputs=RECIPES[name][2]()
        device_recipes[name]={"steps":stages,"return":outputs}
    bindings=encode(device_recipes).decode().replace("<",r"\u003c")
    reference=bounded_file(ROOT/"orbit/reference/nist-measurements.json",250000).decode().replace("<",r"\u003c")
    return (page.replace("__LAB_STYLES__",bounded_file(labs.HERE/"lab.css",100000).decode())
            .replace("__LAB_PANEL__",bounded_file(labs.HERE/"panel.html",200000).decode())
            .replace("__LAB_SOURCES__",labs.browser_sources())
            .replace("__LAB_REFERENCE__",reference)
            .replace("__DEVICE_RECIPES__",bindings)
            .replace("__POCKET_ENTRIES__",data))


def command(a,portable=None):
    if a.operation=="recipes":
        return recipes(),0
    if a.operation=="prepare":
        values=parse(sys.stdin.buffer.read(400001) if a.inputs=="-" else a.inputs,400000)
        result=prepare(a.recipe,values)
        return result,2 if result.get("status")=="NEEDS_INPUT" else 0
    if a.operation=="parts":
        from .parts import inspect
        out=inspect(ROOT,a.parts_dir)
        return out,0 if out["status"] in ("VERIFIED","READY_FOR_LOCAL_CHECK","INCOMPLETE") else 4
    catalog=Catalog(portable)
    service=Service(catalog)
    if a.operation=="counts":
        return catalog.counts(),0
    if a.operation=="catalog":
        return list(catalog.entries.values()),0
    if a.operation=="atlas":
        sys.stdout.buffer.write(atlas(catalog).encode("utf-8"))
        return None,0
    if a.operation=="serve":
        runtime.serve(service)
        return None,0
    if a.operation=="describe":
        return catalog.describe(a.route),0
    if a.operation=="find":
        return service.find(a.query,a.limit),0
    flow=parse(sys.stdin.buffer.read(500001) if a.flow=="-" else a.flow,500000)
    if a.operation=="plan":
        return service.runner.plan(flow),0
    result=service.runner.run(flow,a.approve,a.request_id)
    return result,0 if result["status"]=="EXECUTED" else 3
