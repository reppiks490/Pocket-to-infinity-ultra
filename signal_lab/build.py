"""Assemble the four static calculation modules into one offline HTML file."""
import argparse
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parent


def read(name):
    return (root / name).read_text(encoding="utf-8")


def bundle():
    worker = ["'use strict';"]
    core = read("core.mjs")
    for name in ("sensor", "temporal", "spectral"):
        module = read(name + ".mjs")
        header = "import {" + name + "} from './" + name + ".mjs'\n"
        if core.count(header) != 1 or module.count("export const " + name) != 1:
            raise ValueError("Unexpected calculation module format")
        core = core.replace(header, "")
        body = module.replace("export const " + name, "const " + name)
        worker.append("const " + name + "=(()=>{\n" + body + "\nreturn " + name + "})();")
    worker.append(re.sub(r"^export (?=(async function|function|const) )", "", core, flags=re.M))
    worker.append("""
self.onmessage=async event=>{
 const {id,args}=event.data
 try{
  const value=id==='catalog'?catalog:await dispatch(id,args)
  self.postMessage({value})
 }catch(error){self.postMessage({error:error.message})}
}
""")
    js = "\n".join(worker)
    if re.search(r"^\s*(?:export|import)\b", js, re.M):
        raise ValueError("All runtime imports must be bundled")
    page, ui = read("screen.html"), read("ui.js")
    for utility in ("strict.mjs", "document.mjs"):
        body = read(utility)
        if body.count("export function ") != 1 or re.search(r"^import ", body, re.M):
            raise ValueError("Unexpected browser utility")
        ui = body.replace("export function ", "function ") + "\n" + ui
    if "</script" in ui.lower():
        raise ValueError("Invalid inline script")
    return page.replace("/*__ENGINE__*/", json.dumps(js, ensure_ascii=True).replace("<", r"\u003c")).replace("/*__UI__*/", ui)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    target = root / "Pocket-Signal.html"
    data = bundle().encode("utf-8")
    if parser.parse_args().check:
        if target.read_bytes() != data:
            raise SystemExit("Rebuild Pocket-Signal.html using python3 build.py")
        print("Offline build matches sources byte for byte")
    else:
        target.write_bytes(data)
