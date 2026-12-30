"""Build a portable Home Screen from two verified offline releases, without a package manager."""
import argparse
import ast
import base64
import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

BASE=Path(__file__).resolve().parent
ROOT=BASE.parent
WEB=BASE/"web"
sys.path.insert(0,str(BASE))
from verify_forward import verify,digest,check,extract_json
sys.path.insert(0,str(ROOT/"field_atlas"))
from build import encode_module, create as make_field

MODULES=("contracts","portal","tasks","archive","host","icons","art","panels","studio","home")
def module_bundle():
    code=["(()=>{'use strict';"]
    seen=set()
    for name in MODULES:
        path=WEB/(name+".mjs")
        check(path==path.resolve(),"Physical module "+name)
        code.append(encode_module(path,seen))
        seen.add(path)
    return "\n".join(code)+"\nM_home.start();\n})();"

def dump(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")

def packed(b):
    return base64.b64encode(gzip.compress(b,compresslevel=7,mtime=0)).decode()

def image(raw,n):
    def chunk(k,b):
        return struct.pack(">I",len(b))+k+b+struct.pack(">I",zlib.crc32(k+b))
    check(len(raw)==n*n*4 and 16<=n<=2048,"RGBA size")
    pixels=b''.join(b'\0'+raw[i:i+n*4] for i in range(0,len(raw),n*4))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack(">2I5B",n,n,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(pixels,9))+chunk(b'IEND',b'')

def icons():
    files={}
    for size in (180,192,512):
        name="icon-"+str(size)+".png"
        # Ship reviewed source icons and pinned rasters. A release rebuild
        # never needs an external application or an unpinned SVG renderer.
        f=WEB/name
        check(f.resolve()==f and f.is_file(),"Missing icon")
        raw=f.read_bytes()
        check(raw.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack('>2I',raw[16:24])==(size,size),"Icon dimensions")
        files[name]=raw
    return files

def parameters(recipe):
    params=recipe["parameters"];steps=recipe["example_arguments"]["steps"]
    examples={}
    for key,bindings in params["bindings"].items():
        if key=="steps":return recipe["example_arguments"]
        step,arg=bindings[0].split(".",1)
        examples[key]=next(s for s in steps if s["id"]==step)["arguments"][arg]
    return examples

def studio_actions():
    # Read only literal mappings and previously inspected spreads. Never
    # import or execute the portable runtime to derive a UI option.
    known={}
    def literal(node):
        if isinstance(node,ast.Name) and node.id in known:
            return known[node.id]
        if isinstance(node,ast.Constant) and isinstance(node.value,str):
            return node.value
        check(isinstance(node,ast.Dict),"Nonliteral Studio options")
        item={}
        for k,v in zip(node.keys,node.values):
            values=literal(v) if k is None else {literal(k):literal(v)}
            check(not item.keys()&values.keys(),"Repeated Studio option")
            item.update(values)
        return item
    for src,names in (("local_studio.py",("EXPORTS",)),("local_exports.py",("TABLE","ACTIONS"))):
        tree=ast.parse((ROOT/"pocket_forward"/"execution-bridge"/src).read_text())
        for stmt in tree.body:
            if isinstance(stmt,ast.Assign) and len(stmt.targets)==1:
                name=getattr(stmt.targets[0],"id",None)
                if name in names:
                    known[name]=literal(stmt.value)
    result=known["ACTIONS"]
    check(len(result)==10 and sum(len(v)for v in result.values())==37,"Studio inventory changed")
    return result

def resources(offline):
    proof,archive,docs,routes,recipes=verify(offline)
    field=make_field()
    record=json.loads((ROOT/"reports/field/browser.json").read_bytes())
    check(record["ok"] and record["htmlSha256"]==digest(field) and
          record["pageErrors"]==0 and record["nonlocalRequests"]==0,"Recheck the Field browser release")
    data=json.loads(subprocess.check_output(["node",str(BASE/"collect.mjs")],cwd=ROOT,timeout=20))
    globe=image(base64.b64decode(data["earth"],validate=True),data["size"])
    entries={};specs={}
    def add(name,label,kind,example=None,schema=None,group=None):
        check(name not in entries,"Duplicate name "+name)
        entries[name]=[name,label,kind,group or name.split(".")[0]]
        if kind!="provider":
            check(isinstance(example,dict),"An example is required for "+name)
            specs[name]={"args":example,"schema":schema or {}}
    for name,r in routes.items():
        add(name,r["description"],"local" if r["kind"]=="local_compute" else "provider",
            r.get("example_arguments"),r.get("input_schema"))
    for name,r in recipes.items():
        add(name,r["description"],"workflow",parameters(r),{"required":r["parameters"]["required"]})
    check({x["name"]for x in data["tools"]}=={x["name"]for x in record["invocations"]},"Field browser coverage")
    for t in data["tools"]:
        add(t["name"],t["description"],"field",t["example"],t["inputSchema"],t["group"])
    cfg={"proof":proof,"fieldCount":len(data["tools"]),"fieldSha256":digest(field),"catalog":list(entries.values()),
         "earth":"data:image/png;base64,"+base64.b64encode(globe).decode(),
         "files":{},"kit":{},"studio":studio_actions()}
    kit=extract_json(offline,"offline-kit")
    for kind in ("tools","sources","documents"):
        cfg["kit"][kind]={key:{k:t[k] for k in ("name","bytes","sha256")} for key,t in kit[kind].items()}
    cfg["kit"]["desktop"]={k:kit["desktop"][k]for k in ("name","bytes","sha256")}
    check(set(cfg["kit"]["tools"])<=set(specs),"Unbound standalone")
    assets=[]
    # All large assets stay compressed until selected. The portable ZIP is
    # inside the original Workbench. No second desktop payload is shipped.
    for key,payload in (("workbench",offline),("field",field),("examples",dump(specs).encode())):
        cfg["files"][key]={"bytes":len(payload),"sha256":digest(payload)}
        assets.append('<script type="application/octet-stream" id="asset-'+key+'">'+packed(payload)+'</script>')
    return cfg,"\n".join(assets)

def render(offline):
    cfg,assets=resources(offline)
    files=icons()
    template=(WEB/"index.html").read_text()
    for k,v in (("__STYLE__",(WEB/"style.css").read_text()),("__CONFIG__",dump(cfg)),
                ("__ASSETS__",assets),("__CODE__",module_bundle())):
        check(template.count(k)==1,"Template marker "+k)
        template=template.replace(k,v)
    files["index.html"]=template.encode()
    files["app.webmanifest"]=(dump({"id":"./","name":"Pocket to Infinity","short_name":"Pocket","scope":"./",
        "description":"Local tools, maps and document production with offline receipts.",
        "start_url":"./index.html","display":"standalone","background_color":"#080b16","theme_color":"#080b16",
        "icons":[{"src":"icon-"+str(n)+".png","type":"image/png","sizes":str(n)+"x"+str(n)}
                 for n in (192,512)]})+"\n").encode()
    manifest={n:digest(b)for n,b in sorted(files.items())}
    worker=(WEB/"worker.js").read_text()
    check(worker.count("__ASSET_MAP__")==1,"Cache pins")
    files["sw.js"]=worker.replace("__ASSET_MAP__",dump(manifest)).encode()
    files["SHA256SUMS.txt"]="".join(digest(b)+"  "+n+"\n"for n,b in sorted(files.items())).encode()
    return files

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("workbench",type=Path,help="Verified Pocket-Infinity.html from Pocket Forward")
    p.add_argument("out",type=Path,help="New directory, or existing output with --check")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    check(not args.workbench.is_symlink() and args.workbench.is_file() and args.workbench.stat().st_size<64000000,
          "Use a verified offline page")
    files=render(args.workbench.read_bytes())
    if args.check:
        check(not args.out.is_symlink() and {p.name for p in args.out.iterdir()}==set(files),"Unknown or missing files")
    else:args.out.mkdir(mode=0o700)
    for name,raw in files.items():
        target=args.out/name
        if not args.check:
            with target.open("xb") as f:f.write(raw)
        check(not target.is_symlink() and target.read_bytes()==raw,"Output differs "+name)
    print(json.dumps({"bytes":len(files["index.html"]),"index_sha256":digest(files["index.html"]),
                      "readback":True,"files":len(files)},sort_keys=True))
if __name__=="__main__":main()
