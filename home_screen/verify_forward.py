"""Verify the prior offline browser and portable builds without running their code."""
import argparse
from base64 import b64decode
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile
import zlib

ROOT=Path(__file__).resolve().parents[1]
REPORTS=ROOT/"reports"/"home"/"forward"

def check(ok,why):
    if not ok:
        raise ValueError(why)

def digest(data):
    return sha256(data).hexdigest()

def unique(rows,k):
    out={x[k]:x for x in rows}
    check(len(out)==len(rows),"Duplicate "+k)
    return out

def read(name):
    return json.loads((REPORTS/(name+".json")).read_bytes())

def decode(entry):
    raw=b64decode(entry["data"],validate=True)
    check(len(raw)==entry["bytes"] and digest(raw)==entry["sha256"],"Embedded file digest")
    return raw

def extract_json(page,name):
    tag=b'<script type="application/json" id="'+name.encode()+b'">'
    check(page.count(tag)==1,"Missing embedded "+name)
    start=page.index(tag)+len(tag)
    return json.loads(page[start:page.index(b"</script>",start)])

def verify(page):
    versions=read("runner")["rebuild"]
    native=read("infinity-browser")
    standalone=read("standalone")
    data=read("portable")
    kit_meta=read("everywhere")
    check(digest(page)==versions["Pocket-Infinity.html"]==native["page_sha256"]==read("infinity")["page_sha256"],
          "Offline page differs from browser receipt")
    kit=extract_json(page,"offline-kit")
    check(kit["format"]=="pocket-offline-kit/1","Unknown kit")
    portable=decode(kit["desktop"])
    for key in ("portable","infinity-browser","infinity","everywhere","named","standalone","packs","workbench","ask","exchange"):
        check(read(key)["archive_sha256"]==versions["pocket.zip"]==digest(portable),"Archive lineage "+key)
    check(not any(native[k] for k in ("failures","off_origin_requests","errors")),"Browser errors")
    docs={}
    for name,item in kit["documents"].items():
        data_slice=portable[item["start"]:item["start"]+item["length"]]
        doc=zlib.decompress(data_slice,-15) if item["compressed"] else data_slice
        check(digest(doc)==item["sha256"] and len(doc)==item["bytes"],"Document "+name)
        docs[name]=doc
    check(set(docs)=={"Pocket-Galaxy.html","Pocket-Atlas.html"},"Missing offline experiences")
    with ZipFile(io.BytesIO(portable)) as z:
        check(z.testzip() is None,"Portable CRC")
        routes=unique(json.loads(z.read("ROUTE-INVENTORY.json"))["routes"],"route")
        recipes=unique(json.loads(z.read("recipes.json")),"route")
        check(not (set(routes)&set(recipes)),"Recipe collision")
        for name,raw in docs.items():
            check(z.read(name)==raw,"Document differs from portable archive")
    local={n for n,r in routes.items() if r["kind"]=="local_compute"}
    public={n for n,r in routes.items() if r["kind"]=="public_read"}
    checks=unique(native["checks"],"route")
    receipts=unique(data["receipts"],"route")
    check(local==checks.keys() and set(routes)==receipts.keys()==local|public,"Route inventory mismatch")
    check(data["summary"]["baseline_equal"] and data["summary"]["public_calls"]==0,"Unverified starting contracts")
    diff=unique(native["differences"],"route")
    for name,r in receipts.items():
        check(r["kind"]==routes[name]["kind"] and r["plan"]=="READY_TO_TEST","Unplanned "+name)
        if name in public:
            check(r["execution"]=="NOT_DISPATCHED" and "result_sha256" not in r,"Unexpected dispatch")
            continue
        other=checks[name]
        check(r["execution"]=="EXECUTED" and r["input_sha256"]==other["input_sha256"],"Unverified route "+name)
        for v in (r["input_sha256"],r["result_sha256"],other["result_sha256"]):
            check(re.fullmatch("[0-9a-f]{64}",v),"Incomplete receipt")
        check((r["result_sha256"]==other["result_sha256"])==other["desktop_digest_equal"]==(name not in diff),
              "Undeclared difference "+name)
        if name in diff:
            check(r["result_sha256"]==diff[name]["desktop_sha256"],"Unexpected desktop result")
    exports=unique(standalone["receipts"],"route")
    check(exports.keys()==kit["tools"].keys()==kit_meta["export_sha256"].keys() and exports.keys()<=local,
          "Standalone inventory")
    for name,r in exports.items():
        check(r["status"]=="MATCH" and r["result_sha256"]==receipts[name]["result_sha256"] and
              digest(decode(kit["tools"][name]))==r["tool_sha256"]==kit_meta["export_sha256"][name],
              "Standalone result "+name)
    check(kit["sources"].keys()==kit_meta["source_sha256"].keys(),"Source archive list")
    for name,row in kit["sources"].items():
        check(digest(decode(row))==kit_meta["source_sha256"][name],"Source archive "+name)
    summary=dict(local=len(local),provider_plans=len(public),workflow_count=len(recipes),standalone_subset=len(exports),
                 source_archives=len(kit["sources"]),exact_result_digests=len(local)-len(diff),
                 numeric_comparisons=sorted(diff),external_calls=0,page_sha256=digest(page),archive_sha256=digest(portable))
    return summary,portable,docs,routes,recipes

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("page",type=Path)
    ap.add_argument("--extract",type=Path,help="Write portable ZIP and original browser apps in a new directory")
    args=ap.parse_args()
    summary,portable,docs,_,_=verify(args.page.read_bytes())
    if args.extract:
        args.extract.mkdir(mode=0o700)
        for n,raw in {"Pocket-Portable.zip":portable,**docs}.items():
            with (args.extract/n).open("xb") as f:f.write(raw)
    print(json.dumps(summary,sort_keys=True))

if __name__=="__main__":main()
