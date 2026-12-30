"""Make one self-contained, content-pinned offline HTML file. No network or package installation."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent
MODULES = (
    "lib/core", "lib/places", "lib/coordinates", "lib/geometry", "lib/time", "lib/sky",
    "lib/events", "lib/survey", "lib/globe", "lib/visual", "lib/outputs", "lib/pack", "lib/solar", "lib/dial",
    "lib/observatory", "lib/finder", "lib/catalog",
    "lib/intent", "lib/engine", "web/widgets", "web/dayline", "web/viewer", "web/library", "web/observing", "web/app",
)
DEPS = re.compile(r"^import \{([a-zA-Z0-9_$, ]+)\} from '(\.{1,2}/[\w/.]+\.mjs)';$", re.M)
EXPORT = re.compile(r"^export ((?:async )?(?:function|class|const) )([\w$]+)",re.M)


def encode_module(path, known):
    name = path.stem
    src=path.read_text(encoding="utf8")

    def dependency(m):
        target=(path.parent/m[2]).resolve()
        if target not in known:
            raise ValueError("Unexpected or forward import in "+name)
        return "const {"+m[1]+"}=M_"+target.stem+";"

    text=DEPS.sub(dependency,src)
    symbols=[m[2] for m in EXPORT.finditer(text)]
    text=EXPORT.sub(r"\1\2",text)
    if not symbols or re.search(r"^(import|export) ",text,flags=re.M) or "</script" in text.lower():
        raise ValueError("Unsupported module shape "+name)
    return "const M_"+name+"=(()=>{\n"+text+"\nreturn Object.freeze({"+",".join(symbols)+"});\n})();\n"


def create():
    modules=[]
    known=set()
    for module in MODULES:
        path=ROOT/(module+".mjs")
        if path.resolve()!=path:
            raise ValueError("Use physical source files")
        modules.append(encode_module(path,known))
        known.add(path)
    code="(()=>{'use strict';\n"+"".join(modules)+"\nM_app.boot();\n})();"
    pin=base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()
    facts={}
    pins=dict(re.findall(r"^  (places|earth|sky|observatory):'([a-f0-9]{64})'", (ROOT/"runtime.mjs").read_text(),re.M))
    for name in ("places","earth","sky","observatory"):
        member=ROOT/"data"/"bundle"/(name+".json")
        raw=member.read_bytes()
        if member.is_symlink() or hashlib.sha256(raw).hexdigest()!=pins[name]:
            raise ValueError("Reference index changed")
        facts[name]=json.loads(raw)
    data=json.dumps(facts,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    page=(ROOT/"web/page.html").read_text(encoding="utf8")
    replacements={"__CSS__":(ROOT/"web/atlas.css").read_text(encoding="utf8"),
                  "__JS_HASH__":pin,"__JS_CODE__":code,"__FACTS__":data}
    for field,value in replacements.items():
        if page.count(field)!=1:
            raise ValueError("Template field missing or repeated")
        page=page.replace(field,value)
    return page.encode("utf8")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file",type=Path,help="New output file, or the existing artifact with --check")
    ap.add_argument("--check",action="store_true")
    opt=ap.parse_args()
    b=create()
    if opt.check:
        if opt.file.is_symlink() or opt.file.read_bytes()!=b:
            raise SystemExit("Built HTML differs.")
    else:
        with opt.file.open("xb") as f:
            f.write(b)
    print(json.dumps({"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b),"modules":len(MODULES),
                      "matches":opt.file.read_bytes()==b}))


if __name__=="__main__":
    main()
