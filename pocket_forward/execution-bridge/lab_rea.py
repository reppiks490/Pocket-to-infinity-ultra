"""Source navigation for the reviewed local library. Never opens a user path."""
import ast
from functools import lru_cache
import hashlib
import inspect
import json
from pathlib import Path
from lab_core import tool, require, artifact, TOOLS

BRIDGE=Path(__file__).resolve().parent
DATA=(BRIDGE.parent/"portable"/"REA" if (BRIDGE.parent/"portable").is_dir() else BRIDGE.parent.parent/"REA")


@lru_cache(maxsize=1)
def audits():
    rows=json.loads((DATA/"audits.json").read_bytes())
    from lab_archive import _pins, REPO_NAME
    import re
    references=json.loads((DATA/"fallbacks.json").read_bytes())
    for name, item in references.items():
        require(name not in rows and REPO_NAME.fullmatch(name) and item.get("repo")==name
                and re.fullmatch(r"[a-f0-9]{40}",item.get("revision",""))
                and item.get("upstream")=="setup_required" and not item.get("snapshot")
                and all(n in TOOLS for n in item["portable_equivalents"]), "Invalid pinned reference")
        rows[name]=item
    for name,item in _pins().items():
        if name not in rows:
            rows[name]=dict(repo=name,revision=item["ref"],category="Source selections",
                 audit="Source selection, "+item["license"]+". Review the static dependencies using rea.source_index and obtain the exact text using rea.source_zip.",
                 upstream="setup_required",portable_equivalents=item["bindings"])
        rows[name]["snapshot"]={"revision":item["ref"],"license":item["license"],"files":[f["path"] for f in item["files"]]}
    return rows


@tool("rea.repository","Look up a pinned GitHub repository by owner/name, entry points, dependencies, license and local equivalents",
      {"repo":"numpy/numpy"},{"portable_equivalents":["distribution.bin_widths"],"upstream":"setup_required"})
def repository(repo:str):
    rows=[r for k,r in audits().items() if k.casefold()==repo.strip().casefold()]
    require(len(rows)==1,"Use owner/repository from the pinned catalog")
    return rows[0].copy()


@tool("rea.search","Search the offline source audits by phrase and group results by domain",
      {"query":"scikit-learn/scikit-learn"},{"matches":1})
def audit_search(query:str,limit:int=10):
    q=query.casefold().strip()
    require(2<=len(q)<=120 and 1<=limit<=50)
    rows=[r for r in audits().values() if any(q in r[k].casefold() for k in ("audit","repo","category"))]
    groups={}
    for r in rows[:limit]:
        groups.setdefault(r["category"],[]).append(r["repo"])
    return dict(matches=len(rows),domains=groups)


def _op(route):
    require(route in TOOLS,"Choose an installed extension route by its exact name")
    return TOOLS[route]


@tool("rea.source","Read the Python implementation, example, contract and local source revision for a Pocket extension",
      {"route":"ml.adjusted_rand"},{"symbol":"ari","module":"lab_operations"})
def source(route:str):
    op=_op(route)
    lines,first=inspect.getsourcelines(op.fn)
    body="".join(lines)
    refs=[name for name,x in audits().items() if route in x["portable_equivalents"]]
    return dict(symbol=op.fn.__name__,module=op.fn.__module__,line=first,source=body,
                sha256=hashlib.sha256(body.encode()).hexdigest(),schema=op.schema,example=op.example,
                references=refs)


@tool("rea.export_module","Download the complete local Python module containing the selected extension, including helpers",
      {"route":"distribution.quantile_cut"},{"module":"lab_operations"})
def module(route:str):
    name=_op(route).fn.__module__
    path=BRIDGE/(name+".py")
    require(name.startswith("lab_") and path.parent==BRIDGE and not path.is_symlink())
    return artifact(path.name,"text/x-python",path.read_bytes(),module=name,
                    context="Use inside the matching Pocket execution-bridge source tree.")


@tool("rea.dependencies","Follow local helper calls and imported module names from a registered extension via static syntax analysis",
      {"route":"ml.adjusted_rand"},{"calls":["_counts","_paired","_pairs","ari"]})
def dependencies(route:str):
    op=_op(route)
    path=BRIDGE/(op.fn.__module__+".py")
    require(path.parent==BRIDGE and not path.is_symlink())
    tree=ast.parse(path.read_bytes())
    definitions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    modules={}
    for stmt in tree.body:
        if isinstance(stmt,(ast.Import,ast.ImportFrom)):
            for item in stmt.names:
                modules[item.asname or item.name.split(".")[0]]=getattr(stmt,"module",None) or item.name
    names=set()
    edges=[]
    todo=[op.fn.__name__]
    seen=set()
    while todo:
        key=todo.pop()
        if key in seen:
            continue
        seen.add(key)
        for stmt in definitions[key].body:
            for n in ast.walk(stmt):
                if isinstance(n,ast.Name) and n.id in modules:
                    names.add(modules[n.id])
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in definitions:
                    edges.append([key,n.func.id])
                    todo.append(n.func.id)
    return dict(calls=sorted(seen),edges=edges,imports=sorted(names),
                scope="Direct named functions and top-level imports used in these bodies. Dynamic and attribute calls excluded.")


@tool("rea.contract_diff","Compare two local extension schemas and flag required inputs, dropped fields and type changes",
      {"before":"stock.eoq","after":"stock.production_lot"},{"new_required":["capacity","holding","setup"]})
def contract_diff(before:str,after:str):
    a,b=_op(before).schema,_op(after).schema
    x,y=a["properties"],b["properties"]
    return dict(new_required=sorted(set(b["required"])-set(a["required"])),dropped=sorted(x.keys()-y.keys()),
                changed=sorted(k for k in x.keys()&y.keys() if x[k]!=y[k]))
