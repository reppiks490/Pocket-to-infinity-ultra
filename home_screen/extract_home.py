"""Verify a complete offline Home build and recover both original app files."""
import argparse
from base64 import b64decode
from pathlib import Path
import json
import sys
import zlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify_forward import verify,check,digest
from verify_handoff import hashes


def element(data,name,mime):
    marker=('<script id="'+name+'" type="'+mime+'">').encode()
    alt=('<script type="'+mime+'" id="'+name+'">').encode()
    check(data.count(marker)+data.count(alt)==1,"Expected a single "+name+" element")
    start=data.index(marker if marker in data else alt)+len(marker)
    return data[start:data.index(b"</script>",start)]


def expand(data,name,shape):
    n=shape["bytes"]
    check(isinstance(n,int) and 1<=n<=64000000,"Oversized embedded item")
    payload=b64decode(element(data,"asset-"+name,"application/octet-stream"),validate=True)
    decoder=zlib.decompressobj(31)
    raw=decoder.decompress(payload,n+1)
    check(len(raw)==n and decoder.eof and not decoder.unused_data and
          not decoder.unconsumed_tail and digest(raw)==shape["sha256"],"Damaged "+name)
    return raw


def inspect(folder):
    expected={"index.html","app.webmanifest","sw.js","icon-180.png","icon-192.png","icon-512.png"}
    check(folder.is_dir() and not folder.is_symlink(),"Home directory")
    check({p.name for p in folder.iterdir()}==expected|{"SHA256SUMS.txt"},"Unexpected build members")
    for p in folder.iterdir():
        check(p.is_file() and not p.is_symlink() and p.stat().st_size<80000000,"Home physical files")
    manifest=hashes((folder/"SHA256SUMS.txt").read_bytes())
    check(set(manifest)==expected,"Home manifest")
    for key,pin in manifest.items():
        check(digest((folder/key).read_bytes())==pin,"Different "+key)
    page=(folder/"index.html").read_bytes()
    receipt=HERE.parent/"reports/home/browser.json"
    if receipt.exists():
        check(json.loads(receipt.read_bytes())["index_sha256"]==digest(page),"Browser receipt differs")
    cfg=json.loads(element(page,"catalog","application/json"))
    payload={k:expand(page,k,cfg["files"][k])for k in ("workbench","field","examples")}
    proof,_,_,routes,recipes=verify(payload["workbench"])
    check(proof==cfg["proof"],"Workbench summary")
    field=json.loads((HERE.parent/"reports/field/browser.json").read_bytes())
    check(digest(payload["field"])==cfg["fieldSha256"]==field["htmlSha256"],"Field Atlas release")
    fields={item["name"] for item in field["invocations"]}
    catalog={k:kind for k,_,kind,_ in cfg["catalog"]}
    check(len(catalog)==len(cfg["catalog"]) and len(fields)==cfg["fieldCount"],"Unique names")
    wanted={k:("local" if r["kind"]=="local_compute" else "provider")for k,r in routes.items()}
    wanted.update({k:"field" for k in fields})
    wanted.update({k:"workflow" for k in recipes})
    check(catalog==wanted,"Different catalog")
    examples=json.loads(payload["examples"])
    check(set(examples)=={k for k in catalog if catalog[k]!="provider"},"Unexpected example coverage")
    check(all(isinstance(e.get("args"),dict) for e in examples.values()),"Unnamed inputs")
    return dict(index_sha256=digest(page),workbench_sha256=digest(payload["workbench"]),field_sha256=digest(payload["field"]),
                examples=len(examples),provider_plans=proof["provider_plans"],network_calls=0),payload


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("build",type=Path)
    ap.add_argument("--extract",type=Path,help="A new output folder for reviewed local components")
    opt=ap.parse_args()
    summary,data=inspect(opt.build)
    if opt.extract:
        opt.extract.mkdir(mode=0o700)
        for key,name in (("workbench","Pocket-Infinity.html"),("field","Pocket-Field-Atlas.html"),("examples","examples.json")):
            p=opt.extract/name
            with p.open("xb")as f:f.write(data[key])
            check(p.read_bytes()==data[key],"Export failed")
    print(json.dumps(summary,sort_keys=True))

if __name__=="__main__":
    main()
