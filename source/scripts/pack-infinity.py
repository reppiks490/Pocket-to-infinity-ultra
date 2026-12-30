"""Make an offline edition with a pinned CPython WebAssembly runtime. Run after pack-everywhere.py."""
from pathlib import Path
import io
import base64
import json
import tarfile
import hashlib
import zipfile
import sys

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=ROOT/"browser-runtime"
BUILD=ROOT/"build-galaxy"
EVIDENCE=BUILD/"evidence"
PIN="sha512-22UBuhOJawj7vKUnS7/F3xK+515LJdjiMAHoCfuS6/PbHiOrSQVnYwDe+2sbVwiOZ3sMMexdXICew6NqOMQGgA=="


def require(value):
    if not value:
        raise ValueError("Runtime or input archive verification failed")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def block(raw):
    return {"bytes":len(raw),"sha256":sha(raw),"data":base64.b64encode(raw).decode("ascii")}


def encode(value):
    return json.dumps(value,separators=(",",":"),ensure_ascii=True,allow_nan=False).replace("<",r"\u003c")


def runtime():
    raw=(RUNTIME/"pyodide-0.29.3.tgz").read_bytes()
    require("sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode("ascii")==PIN)
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as tar:
        def get(name):
            f=tar.getmember("package/"+name)
            require(f.isfile() and f.size<=9000000)
            return tar.extractfile(f).read()
        pkg=json.loads(get("package.json"))
        require(pkg["name"]=="pyodide" and pkg["version"]=="0.29.3" and pkg["license"]=="MPL-2.0")
        body=(RUNTIME/"worker.js").read_text()
        marker="/*POCKET_BRIDGE*/"
        require(body.count(marker)==1)
        worker=body.replace(marker,encode((RUNTIME/"bridge.py").read_text())).encode()
        # Use both original scripts verbatim. Python source is constant at build time.
        program=b"\n".join([get("pyodide.js"),get("pyodide.asm.js"),worker])
        assets=dict(script=block(program),wasm=block(get("pyodide.asm.wasm")),
                    stdlib=block(get("python_stdlib.zip")),lock=block(get("pyodide-lock.json")))
        require(get("pyodide.asm.wasm")[:4]==b"\0asm")
        with zipfile.ZipFile(io.BytesIO(get("python_stdlib.zip"))) as z:
            require(z.testzip() is None)
    info=json.loads((RUNTIME/"NOTICE.json").read_bytes())
    require(info["integrity"]==PIN)
    notices=["Pocket to Infinity • Offline Python engine",json.dumps(info,indent=2)]
    for item in info["components"]:
        name=item["name"]
        require(Path(name).name==name)
        notices.extend([item["source"],(RUNTIME/"notices"/name).read_text()])
    return assets,"\n\n".join(notices)


def main():
    assets,notices=runtime()
    base=(BUILD/"Pocket-Everywhere.html").read_bytes()
    spec=json.loads((EVIDENCE/"everywhere.json").read_text())
    desktop=(BUILD/"pocket.zip").read_bytes()
    require(sha(base)==spec["page_sha256"] and sha(desktop)==spec["archive_sha256"])
    with zipfile.ZipFile(io.BytesIO(desktop)) as z:
        require(z.testzip() is None)
        rows=json.loads(z.read("ROUTE-INVENTORY.json"))["routes"]
        tools=[{k:r[k] for k in ("route","description","example_arguments","input_schema","runtime","standalone") if k in r}
               for r in rows if r["kind"]=="local_compute"]
        recipes=json.loads(z.read("recipes.json"))
        require(len(tools)==spec["portable_tools"])
    data={"tools":tools,"recipes":recipes,"notices":notices}
    js=(RUNTIME/"controller.js").read_text()
    require("</script" not in js.lower())
    elements=('<script id="native-tools" type="application/json">'+encode(data)+'</script>\n'
              '<script id="native-resources" type="application/json">'+encode(assets)+'</script>\n'
              '<script>'+js+'</script>\n')
    marker='<!--POCKET_NATIVE-->'
    text=base.decode("utf8")
    require(text.count(marker)==1 and text.count("script-src 'unsafe-inline';")==1)
    # Blob workers inherit the document policy. There is no connection or script origin.
    text=text.replace("script-src 'unsafe-inline';",
                      "script-src 'unsafe-inline' 'wasm-unsafe-eval'; worker-src blob:; connect-src 'none';")
    page=text.replace(marker,elements).encode()
    (BUILD/"Pocket-Infinity.html").write_bytes(page)
    receipt=dict(runtime="Pyodide 0.29.3",runtime_sri=PIN,page_bytes=len(page),page_sha256=sha(page),
                 archive_sha256=sha(desktop),tools=len(tools),workflows=len(recipes),
                 resources={k:{s:item[s] for s in ["bytes","sha256"]} for k,item in assets.items()})
    (EVIDENCE/"infinity.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("Pocket-Infinity.html",len(page),sha(page),len(tools),"local bindings")


if __name__=="__main__":
    main()
