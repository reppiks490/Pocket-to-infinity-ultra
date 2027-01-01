"""Verify acceptance receipt integrity and internal accounting without dispatching code."""
import hashlib,io,json,re,stat,sys,zipfile
MAX=2*1024*1024
IDS=["AQ%02d"%i for i in range(1,20)]
BLOCKED={"AQ07","AQ14","AQ19"}
MAIN="a95d82db1019157b0c17f49c13caba6b03be8b21"
PARENT="1081b5453379ba2c7213b613e1c5e81f661deb53"
SHA=re.compile(r"[0-9a-f]{64}")
COMMIT=re.compile(r"[0-9a-f]{40}")
def need(v):
    if not v:raise ValueError("invalid_receipt")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d);d[k]=v
    return d
def parse(b):
    return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:need(False))
def read(raw):
    need(type(raw) is bytes and len(raw)<=MAX)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist();names=[x.filename for x in infos]
        need(1<=len(names)<=40 and len(set(x.casefold() for x in names))==len(names))
        need(sum(x.file_size for x in infos)<=MAX)
        for x in infos:
            need(re.fullmatch(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)?",x.filename) and not any(y in (".","..") for y in x.filename.split("/")))
            need(not x.is_dir() and not(x.flag_bits&1) and stat.S_IFMT(x.external_attr>>16) in (0,stat.S_IFREG) and x.compress_type in (0,8))
        need(z.testzip() is None)
        return {k:z.read(k) for k in names}
def verify(raw,expected):
    need(type(expected) is str and SHA.fullmatch(expected) and sha(raw)==expected)
    f=read(raw);seen={}
    for line in f["SHA256SUMS"].decode().splitlines():
        d,k=line.split("  ",1);need(SHA.fullmatch(d) and k not in seen);seen[k]=d
    need(set(seen)==set(f)-{"SHA256SUMS"} and all(sha(f[k])==v for k,v in seen.items()))
    ix=parse(f["INDEX.json"]);pins=parse(f["PINS.json"]);pre=parse(f["PREFLIGHT.json"])
    need(ix["format"]=="alpha-quarry-acceptance4-receipt" and ix["main"]==MAIN and ix["parent"]==PARENT and ix["source_changes"]==0 and ix["prior_third_pending"]==sorted(BLOCKED))
    entries=ix["missions"];need([x["mission"] for x in entries]==IDS)
    wanted={"INDEX.json","PINS.json","PREFLIGHT.json","README.md","HANDOFF.md","check_receipt.py","test_receipt.py","MANIFEST.json","SHA256SUMS"}
    by_layer={}
    need(type(pins) is list and len(pins)==54)
    for p in pins:
        mid=p["mission"];layer=p["layer"];need(mid in IDS and layer in (1,2,3) and (layer,mid) not in by_layer)
        need(type(p["pr"]) is int and p["pr"]>0 and COMMIT.fullmatch(p["head"]) and SHA.fullmatch(p["sha256"]) and type(p["bytes"]) is int and p["bytes"]>0)
        need(p["path"].startswith("portable_alpha_quarry/v2/"+mid.lower()+"/") and p["path"].endswith(".zip"))
        by_layer[(layer,mid)]=p
    need({m for l,m in by_layer if l==1}==set(IDS) and {m for l,m in by_layer if l==2}==set(IDS) and {m for l,m in by_layer if l==3}==set(IDS)-BLOCKED)
    for (l,m),p in by_layer.items():
        if l>1:need(p["parent"]==by_layer[(l-1,m)]["head"] and p["pr"]==by_layer[(l-1,m)]["pr"])
    need(pre["main"]==MAIN and pre["distinct"]==636 and pre["conflicts"]==[] and pre["againstMain"]==[] and len(pre["counts"])==21)
    need(sum(x["count"] for x in pre["counts"])==636 and all(x["count"]==x["added"] for x in pre["counts"]))
    refs={x["pr"]:x["head"] for x in pre["counts"]};need(len(refs)==21 and refs[135]==PARENT)
    approved=0;declared=0;unknown=[];pending=[]
    for x in entries:
        mid=x["mission"];p=by_layer[(2 if mid in BLOCKED else 3,mid)]
        need(x["head"]==p["head"]==refs[p["pr"]] and x["pr"]==p["pr"])
        if x["status"]=="accepted":
            k="evidence/"+mid+".md";wanted.add(k);need(x["evidence_path"]==k and sha(f[k])==x["evidence_sha256"] and len(f[k])==x["evidence_bytes"])
            need(type(x["reported_cli_invocations"]) is int and x["reported_cli_invocations"]>0 or x["reported_cli_invocations"] is None)
            if x["reported_cli_invocations"] is None:unknown.append(mid)
            else:declared+=x["reported_cli_invocations"]
            approved+=1
        else:
            need(x["status"]=="pending" and x["evidence_path"] is None and x["reported_cli_invocations"] is None);pending.append(mid)
    need(set(f)==wanted)
    need(ix["accepted_count"]==approved and ix["pending"]==pending and ix["reported_cli_invocations_sum"]==declared and ix["count_unreported"]==unknown)
    man=parse(f["MANIFEST.json"])
    need(man["mission"]=="AQ20-V2-ACCEPTANCE4" and man["parent"]==PARENT)
    paths=set()
    for r in man["files"]:
        k=r["path"];need(k not in paths and k in f and len(f[k])==r["bytes"] and sha(f[k])==r["sha256"]);paths.add(k)
    need(paths==wanted-{"MANIFEST.json","SHA256SUMS"})
    return {"status":"receipt_consistent","accepted":approved,"pending":pending,"reported_cli_invocations_sum":declared,"count_unreported":unknown,"prior_source_pins":len(pins),"preflight_additions":636,"runtime_replayed":False}
def main():
    try:
        need(len(sys.argv)==2)
        print(json.dumps(verify(sys.stdin.buffer.read(MAX+1),sys.argv[1]),sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,UnicodeError,zipfile.BadZipFile,RuntimeError,OSError,RecursionError,AttributeError):
        print('{"error":"invalid_receipt"}');return 2
if __name__=="__main__":sys.exit(main())
