"""Read the included source selections. No remote resolution or user-supplied paths."""
from __future__ import annotations
import ast
import hashlib
import json
import re
from pathlib import Path
from lab_core import TOOLS, tool, require, artifact
from lab_capsules import seal, zip_bytes
from lab_rea import DATA

UPSTREAM=DATA/"upstream"
REPO_NAME=re.compile(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,84}/[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,84}")


def _read(path,limit=196608):
    require(path.is_file() and not path.is_symlink() and UPSTREAM.resolve() in path.resolve().parents
            and path.stat().st_size<=limit,"Source snapshot missing or outside the offline archive")
    return path.read_bytes()


def _pins():
    pins={}
    require(UPSTREAM.is_dir() and not UPSTREAM.is_symlink())
    for path in sorted(UPSTREAM.glob("*/*/PIN.json")):
        pin=json.loads(_read(path,32768))
        repo=path.parent.relative_to(UPSTREAM).as_posix()
        require(REPO_NAME.fullmatch(repo) and repo==pin["repo"] and re.fullmatch("[0-9a-f]{40}",pin["ref"]))
        require(pin["files"] and len(pin["files"])<=40 and
                len({f["archive"] for f in pin["files"]})==len(pin["files"]))
        require(any(f["archive"]=="LICENSE.txt" for f in pin["files"]))
        require(all(x in TOOLS for x in pin["bindings"]),"Unavailable linked route")
        pins[repo]=pin
    require(0<len(pins)<=150,"Unexpected source archive size")
    return pins


def _pin(repo):
    p=next((v for k,v in _pins().items() if k.casefold()==repo.strip().casefold()),None)
    require(p,"Use an exact owner/repository from rea.snapshots")
    return p


def _contents(info,item):
    path=item["archive"]
    require(all(re.fullmatch("[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}",x) for x in path.split("/"))
            and path.endswith(".txt"),"Invalid source path")
    b=_read(UPSTREAM/info["repo"]/path)
    require(len(b)==item["bytes"] and hashlib.sha256(b).hexdigest()==item["sha256"],
            "Source changed. Restore the original archive before using this entry.")
    return b


def _summary(info):
    return dict(repo=info["repo"],revision=info["ref"],license=info["license"],
                files=len(info["files"]),bytes=sum(x["bytes"] for x in info["files"]),
                source="https://github.com/"+info["repo"]+"/tree/"+info["ref"],bindings=info["bindings"],
                role=info["role"])


@tool("rea.snapshots","Inventory included GitHub source files, commit pins, notices, sizes and matching local tools",
      {"query":"lineclip"},{"matches":1,"projects":[{"repo":"mapbox/lineclip","license":"ISC"}]})
def snapshots(query:str=""):
    q=query.casefold().strip()
    require(len(q)<=160)
    rows=[_summary(info) for info in _pins().values()
          if q in " ".join([info["repo"],info["license"],*info["bindings"],*(item["path"] for item in info["files"])]).casefold()]
    return dict(matches=len(rows),projects=rows,
                scope="Selected source files and their notices only. Upstream installations and accounts are separate.")


@tool("rea.source_zip","Verify a pinned selection and package its original source bytes, notices and checksums for offline review",
      {"repo":"mapbox/lineclip"},{"repository":"mapbox/lineclip","license":"ISC"})
def source_zip(repo:str):
    info=_pin(repo)
    r=info["repo"]
    files={item["archive"]:_contents(info,item) for item in info["files"]}
    files["PIN.json"]=_read(UPSTREAM/r/"PIN.json")
    files["README.txt"]=("Pinned source selection from https://github.com/"+r+"/tree/"+info["ref"]+
               "\nRead LICENSE.txt. PIN.json identifies original paths, Git blobs and SHA-256 values.\n"
               "Text suffixes keep the snapshots inert. These bytes cover selected files only.\n"
               "The independently implemented Pocket tools, if any, have separate local contracts.\n").encode()
    return artifact(r.replace("/","-")[:68]+"-source.zip","application/zip",zip_bytes(seal(files)),
                    repository=r,revision=info["ref"],license=info["license"],paths=[f["path"] for f in info["files"]])


@tool("rea.code_search","Search source lines across the pinned selections with exact line numbers, commit links and a result cap",
      {"query":"function clipPolygon","repo":"mapbox/lineclip"},{"count":1})
def code_search(query:str,repo:str="",limit:int=15):
    term=query.strip().casefold()
    require(2<=len(term)<=128 and 1<=limit<=60 and "\n" not in term)
    rows=[]
    count=0
    for info in ([_pin(repo)] if repo else _pins().values()):
        for item in info["files"]:
            if item["archive"]=="LICENSE.txt":
                continue
            lines=_contents(info,item).decode().splitlines()
            for line,text in enumerate(lines,1):
                match=text.casefold().find(term)
                if match<0:
                    continue
                count+=1
                if len(rows)<limit:
                    rows.append(dict(repo=info["repo"],path=item["path"],line=line,
                                     snippet=text[max(0,match-110):match+180],
                                     url="https://github.com/"+info["repo"]+"/blob/"+info["ref"]+"/"+item["path"]+"#L"+str(line)))
    return dict(count=count,hits=rows,truncated=len(rows)<count)


def _parse(filename,text):
    symbols=[]
    dependencies=set()
    if filename.endswith(".py"):
        tree=ast.parse(text)
        for stmt in tree.body:
            if isinstance(stmt,(ast.FunctionDef,ast.ClassDef,ast.AsyncFunctionDef)):
                symbols.append({"name":stmt.name,"line":stmt.lineno,"kind":"class" if isinstance(stmt,ast.ClassDef) else "function"})
            if isinstance(stmt,ast.Import):
                dependencies.update(i.name for i in stmt.names)
            if isinstance(stmt,ast.ImportFrom):
                dependencies.add("."*stmt.level+(stmt.module or ""))
        extractor="Python AST, top-level names"
    else:
        for n,line in enumerate(text.splitlines(),1):
            m=re.match(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(function|class|interface|enum)\s+([A-Za-z_$][\w$]*)",line)
            if m:
                symbols.append(dict(name=m.group(2),line=n,kind=m.group(1)))
            dependencies.update(re.findall(r'''(?:from\s+|require\(\s*|import\s+)['"]([^'"]+)['"]''',line))
        extractor="JS/TS textual declaration scan, incomplete for dynamic and anonymous exports"
    return dict(path=filename,extractor=extractor,lines=len(text.splitlines()),dependencies=sorted(dependencies),
                named_declarations=len(symbols),symbols=symbols[:100])


@tool("rea.source_index","Build a static symbol index and dependency view from the inspected Python, TypeScript or JavaScript source",
      {"repo":"mapbox/lineclip"},{"files":[{"named_declarations":4,"dependencies":[]}]})
def source_index(repo:str):
    info=_pin(repo)
    rows=[_parse(f['path'],_contents(info,f).decode()) for f in info['files'] if f["archive"]!="LICENSE.txt"]
    return dict(repository=info['repo'],files=rows,revision=info['ref'],execution="none",
                warning="Dependencies are references in the selected text. Optional imports and indirect loading may be absent.")


@tool("rea.inventory_bom","Generate a CycloneDX 1.5 JSON BOM of the archived source files with source hashes and repository licenses",
      {"query":"lineclip"},{"components":1})
def inventory_bom(query:str=""):
    term=query.casefold().strip()
    components=[]
    for repo,info in _pins().items():
        if term not in repo.casefold():
            continue
        for f in info['files']:
            if f['archive']=="LICENSE.txt":
                continue
            _contents(info,f)
            components.append({"type":"file","group":repo,"name":f["path"],"version":info["ref"],
                    "bom-ref":repo+"@"+info["ref"]+"/"+f["path"],
                    "licenses":[{"license":{"id":info["license"]}}],
                    "hashes":[{"alg":"SHA-256","content":f["sha256"]}],
                    "externalReferences":[{"type":"vcs","url":"https://github.com/"+repo+"/blob/"+info["ref"]+"/"+f["path"]}]})
    require(components,"No matching source selections")
    body={"bomFormat":"CycloneDX","specVersion":"1.5","version":1,"components":components}
    return artifact("sources.cdx.json","application/json",json.dumps(body,separators=(",",":")),
                    components=len(components),scope="Repository licenses and included sources only. No full dependency closure inferred.")

