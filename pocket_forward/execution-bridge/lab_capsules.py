"""Self-contained exports for reviewed, local Python routes.

Inputs choose only installed names. No code, paths, sources or shell strings
are accepted from the caller. The service returns bytes and runs nothing.
"""
import ast
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from lab_core import TOOLS, require, tool, artifact

ROOT=Path(__file__).resolve().parent
# Modules requiring their own installation context cannot be copied as a tool.
CONTEXT_MODULES=frozenset(("lab_rea","lab_capsules","lab_plans","lab_archive"))
ALLOWED_STDLIB=frozenset("""
__future__ ast array base64 binascii bisect calendar cmath collections colorsys configparser
copy csv dataclasses datetime decimal difflib fractions functools gzip hashlib heapq html
inspect io itertools json math operator pathlib plistlib random re statistics string struct
textwrap tokenize typing unicodedata xml zipfile zlib
""".split())


def zip_bytes(parts):
    """Stable in-memory ZIP with owner-independent permissions, paths and time."""
    data=io.BytesIO()
    with zipfile.ZipFile(data,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(parts.items()):
            require(all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._-]*",p) and len(p)<=100
                        for p in name.split("/")),"Invalid archive member")
            i=zipfile.ZipInfo(name,(2026,1,1,0,0,0))
            i.create_system=3
            i.external_attr=0o100644<<16
            z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
    return data.getvalue()


def seal(parts):
    return {**parts,"SHA256SUMS.txt":"".join(hashlib.sha256(b).hexdigest()+"  "+k+"\n"
                                       for k,b in sorted(parts.items())).encode()}


def _module(name):
    require(re.fullmatch("lab_[a-z_]+",name) and name not in CONTEXT_MODULES,"Tool requires the full Pocket runtime")
    path=ROOT/(name+".py")
    require(path.parent==ROOT and not path.is_symlink() and path.is_file() and path.stat().st_size<=190000)
    return path.read_text(encoding="utf-8")


def portable(name):
    return name in TOOLS and TOOLS[name].fn.__module__.startswith("lab_") and TOOLS[name].fn.__module__ not in CONTEXT_MODULES


def _trim(source,skip):
    lines=source.splitlines(keepends=True)
    for stmt in ast.parse(source).body:
        if skip(stmt):
            for line in range(stmt.lineno-1,stmt.end_lineno):
                lines[line]="\n"
    return "".join(lines)


def _collect(start):
    """Resolve static local imports from reviewed modules only.

    Keep complete implementation modules and helpers. Drop file pack
    registration side effects and the main server's route loader.
    """
    todo=[start]
    files={}
    std=set()
    while todo:
        name=todo.pop()
        key=name+".py"
        if key in files:
            continue
        source=_module(name)
        if name=="lab_core":
            source=_trim(source,lambda stmt:isinstance(stmt,ast.FunctionDef) and stmt.name=="routes")
            needle="from pocket_executor import Refused, Route, canonical, MAX_INPUT"
            require(source.count(needle)==1,"Unsupported core layout")
            source=source.replace(needle,CORE_PRELUDE)
        if name=="lab_files":
            source=_trim(source,lambda stmt:isinstance(stmt,ast.Import) and
                         all(i.name.startswith("lab_files_") for i in stmt.names))
        files[key]=source.encode("utf-8")
        require(len(files)<=12)
        for node in ast.walk(ast.parse(source)):
            if isinstance(node,ast.Import):
                deps=[n.name for n in node.names]
            elif isinstance(node,ast.ImportFrom):
                require(not node.level)
                deps=[node.module]
            else:
                continue
            for dep in deps:
                pkg=dep.split(".")[0]
                if pkg.startswith("lab_"):
                    todo.append(pkg)
                else:
                    require(pkg in ALLOWED_STDLIB,"This tool needs the full Pocket runtime")
                    std.add(pkg)
    return files,sorted(std)


CORE_PRELUDE='''MAX_INPUT=32768
class Refused(ValueError):
    pass
def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
'''

MAIN='''"""Standalone Pocket tool. Use --describe, --example, or send JSON to stdin."""
import base64,hashlib,json,sys
from lab_core import TOOLS,canonical,MAX_INPUT
import __TOOL_MODULE__

def distinct(pairs):
    obj=dict(pairs)
    if len(obj)!=len(pairs):raise ValueError("Duplicate key")
    return obj

def run():
    op=TOOLS["__TOOL_NAME__"]
    opts=sys.argv[1:]
    if opts==["--describe"]:
        return canonical(dict(route=op.name,description=op.description,schema=op.schema,example=op.example))+b"\\n"
    if not set(opts)<={"--example","--emit"} or len(opts)!=len(set(opts)):
        raise ValueError("Unknown option")
    if "--example" in opts:
        args=op.example
    else:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise ValueError("Input too large")
        args=json.loads(raw.decode("utf-8"),object_pairs_hook=distinct)
    data=op.validate(args)
    result=op.execute(data,None)
    if "--emit" in opts:
        if not isinstance(result.get("file"),dict):raise ValueError("No file")
        blob=base64.b64decode(result["file"]["base64"],validate=True)
        if len(blob)!=result["bytes"] or hashlib.sha256(blob).hexdigest()!=result["sha256"]:raise ValueError("Digest mismatch")
        return blob
    return canonical(dict(route=op.name,status="EXECUTED",input_sha256=hashlib.sha256(canonical(data)).hexdigest(),
                          result_sha256=hashlib.sha256(canonical(result)).hexdigest(),result=result))+b"\\n"

if __name__=="__main__":
    try:
        sys.stdout.buffer.write(run())
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError):
        sys.exit("Refused. Check --describe, supply <=32 KiB of JSON and use --emit only for file tools.")
'''


@tool("rea.tool_bundle","Export one local tool as a standalone Python zipapp with all local helpers, schema, example and checksums",
      {"route":"doc.xlsx_create"},{"entry":"doc.xlsx_create","runtime":"Python 3.10+"})
def export_tool(route:str):
    require(portable(route),"Choose a computational extension with standalone support")
    op=TOOLS[route]
    name=op.fn.__module__
    files,stdlib=_collect(name)
    files["__main__.py"]=MAIN.replace("__TOOL_MODULE__",name).replace("__TOOL_NAME__",route).encode()
    contract={"route":route,"description":op.description,"input_schema":op.schema,"example_arguments":op.example,
              "expected_subset":op.expected,"modules":sorted(files),"runtime":"Python 3.10+","stdlib":sorted(set(stdlib)|{"sys","json","base64","hashlib"})}
    files["CONTRACT.json"]=(json.dumps(contract,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()
    files["README.txt"]=("Pocket to Infinity — "+route+"\n"+
        "Run with python3 -I -B "+route+".pyz --example or pipe a JSON object to stdin.\n"+
        "Use --describe for the contract and --emit to stream a generated file.\n"+
        "This is also a standard ZIP containing readable Python modules and their SHA-256 digests.\n"+
        "Only the named function is dispatched. Sibling functions remain as source context.\n"+
        "The archive contains Pocket implementations. No third-party installation is needed.\n").encode()
    return artifact(route+".pyz","application/zip",zip_bytes(seal(files)),entry=route,
                    runtime=contract["runtime"],stdlib=contract["stdlib"],modules=contract["modules"])
