"""Private browser worker. All calls are named, local operations. No Python supplied by the page is evaluated."""
import sys
from pathlib import Path
import json
import zipfile

sys.dont_write_bytecode = True
ROOT = Path("/pocket")
ROOT.mkdir(exist_ok=True)
with zipfile.ZipFile("/Pocket.zip") as z:
    # The parent verifies the full archive against the baked-in digest before launch.
    for info in z.infolist():
        name = info.filename
        if name.startswith(("source/","REA/")) or name in (
                "Pocket-Galaxy.html","ROUTE-INVENTORY.json","recipes.json","SOURCE_PROVENANCE.md"):
            if ".." in name.split("/") or "\\" in name or name.startswith("/") or info.file_size > 12000000:
                raise ValueError("Unexpected packaged resource")
            z.extract(info,ROOT)
Path("/Pocket.zip").unlink()
sys.path.insert(0,str(ROOT/"source"/"execution-bridge"))
from pocket_executor import Executor, ProviderError, canonical, digest
from workflow import run_workflow
from security_boundary import parse_frame


def offline(*args, **kwargs):
    raise ProviderError("Network access is disabled in the offline edition")


engine = Executor(http=offline)
local_names = {n for n,r in engine.routes.items() if r.kind == "local_compute"}
inventory = [r for r in json.loads((ROOT/"ROUTE-INVENTORY.json").read_bytes())["routes"] if r["kind"]=="local_compute"]
if local_names != {r["route"] for r in inventory}:
    raise RuntimeError("Installed browser contracts differ from the archive")
recipes = json.loads((ROOT/"recipes.json").read_bytes())


def handle(data):
    if not isinstance(data,dict) or set(data)!={"operation","request"} or type(data["request"]) is not dict:
        raise ValueError()
    op, request = data["operation"], data["request"]
    if op=="list" and not request:
        return {"tools":[{k:r[k] for k in ("route","description","example_arguments","input_schema","runtime","standalone") if k in r}
                         for r in inventory],"recipes":recipes,"python":sys.version.split()[0]}
    mode=request.get("mode","execute")
    if mode not in ("execute","plan"):
        raise ValueError()
    if op=="find":
        from local_discovery import find
        return find(engine,request,recipes)
    if op=="task":
        from local_delivery import run_local_task
        return run_local_task(engine, request)
    if op=="execute" and set(request) <= {"route","arguments","mode"}:
        if isinstance(request.get("route"),str) and request["route"].startswith("workflow."):
            from local_recipes import bind
            return run_workflow(engine,bind(engine,request["route"],request.get("arguments"),recipes),mode)
        if request.get("route") not in local_names:
            return {"status":"UNAVAILABLE_LOCALLY","attempted":False,"detail":"This route has no local execution binding."}
        if not isinstance(request.get("arguments"),dict):
            raise ValueError()
        out = engine.run(request["route"],request["arguments"],mode)
        if out["status"]=="EXECUTED" and out["result_sha256"]!=digest(out["result"]):
            raise ValueError()
        return out
    if op=="workflow" and set(request)=={"steps","mode"}:
        steps=request["steps"]
        if (not isinstance(steps,list) or not 1<=len(steps)<=16 or
                any(type(s) is not dict or s.get("route") not in local_names for s in steps)):
            raise ValueError()
        return run_workflow(engine,steps,mode)
    raise ValueError()


def invoke(text):
    try:
        if len(text)>65536:
            raise ValueError()
        result=handle(parse_frame(text.encode()))
        if not isinstance(result,dict):
            raise ValueError()
        return canonical({**result, "runtime":"browser-python"}).decode()
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError):
        return '{"status":"REFUSED","attempted":false,"detail":"Check request size, name and input format."}'
