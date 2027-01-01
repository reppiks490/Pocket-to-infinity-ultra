"""Exact sixth-cycle acceptance receipt integrity and accounting, no code dispatch."""
import hashlib,io,json,re,stat,sys,zipfile
MAX=2*1024*1024
IDS=["AQ%02d"%i for i in range(1,20)]
BLOCKED={"AQ07","AQ14","AQ19"}
NEW={"AQ04","AQ05","AQ08","AQ12","AQ13","AQ18"}
OBS={"AQ05":(["AQ05"],3),"AQ08":(["AQ08"],5),"AQ12":(["AQ12"],4),"AQ13":(["AQ13"],4),"AQ16":(["AQ16"],3),"AQ18":(["AQ04","AQ18"],33)}
MAIN="cc78729e3a1dcd5bb3c5c6e78f1748e18c25dcb6"
PARENT="fee3187ab5eb21a3d0537c849e04806dd4a94f92"
REV4={"head":PARENT,"sha256":"2c17844b2c7a127d0ca9fc738fd72e961a339d924acf0d40b156321ed53891bf","bytes":705922,"source_packages":60,"logical_paths":616}
ACCEPT4={"head":"fde13f3aafd94f2833e0ce356f70afc75ac1ae2e","sha256":"c85a60c14594dd812baeb313ecc3aa4d6a9cfbbc87b46ea879619ce76805e383","bytes":50237,"accepted_stacks":19}
PHYSICAL={"pr":133,"head":"1e278b1495c963b81e005799229bb0b377059cec","logical_paths":616,"separate_acceptance_members":28}
COORD={"pr":87,"head":"8e69520b1a2dcbb9b5868ba6388514a10fff5c31","path":"coordination/teams/alpha-quarry.md","blob":"1f4d1c849f7a98bffc362da0d7cbf3e9a3329283"}
SHA=re.compile(r"[0-9a-f]{64}")
COMMIT=re.compile(r"[0-9a-f]{40}")
def need(v):
    if not v:raise ValueError("invalid_receipt")
def digest(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d);d[k]=v
    return d
def parse(b):return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:need(False))
def read(raw):
    need(type(raw) is bytes and len(raw)<=MAX)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist();names=[x.filename for x in infos]
        need(1<=len(names)<=24 and len(set(x.casefold() for x in names))==len(names) and sum(x.file_size for x in infos)<=MAX)
        for x in infos:
            need(re.fullmatch(r"[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)?",x.filename) and not any(y in (".","..") for y in x.filename.split("/")))
            need(not x.is_dir() and not(x.flag_bits&1) and stat.S_IFMT(x.external_attr>>16) in (0,stat.S_IFREG) and x.compress_type in (0,8))
        need(z.testzip() is None);return {k:z.read(k) for k in names}
def verify(raw,expected):
    need(type(expected) is str and SHA.fullmatch(expected) and digest(raw)==expected)
    f=read(raw);seen={}
    wanted={"INDEX.json","PINS.json","PREFLIGHT.json","README.md","HANDOFF.md","check_receipt6.py","test_receipt6.py","MANIFEST.json","SHA256SUMS"}|{"evidence/"+k+".md" for k in OBS}
    need(set(f)==wanted)
    for line in f["SHA256SUMS"].decode().splitlines():
        d,k=line.split("  ",1);need(SHA.fullmatch(d) and k not in seen);seen[k]=d
    need(set(seen)==set(f)-{"SHA256SUMS"} and all(digest(f[k])==v for k,v in seen.items()))
    x=parse(f["INDEX.json"]);pins=parse(f["PINS.json"]);pre=parse(f["PREFLIGHT.json"])
    need(x["format"]=="alpha-quarry-acceptance6-receipt" and x["main"]==MAIN and x["parent"]==PARENT and x["source_changes"]==0)
    need(x["revision4"]==REV4 and x["acceptance4"]==ACCEPT4 and x["physical_proof"]==PHYSICAL and x["coordination"]==COORD and x["prior_third_pending"]==sorted(BLOCKED))
    by={}
    need(type(pins) is list and len(pins)==60)
    for p in pins:
        mid=p["mission"];l=p["layer"]
        need(mid in IDS and l in (1,2,3,4) and (l,mid) not in by and type(p["pr"]) is int and p["pr"]>0 and COMMIT.fullmatch(p["head"]) and SHA.fullmatch(p["sha256"]) and type(p["bytes"]) is int and p["bytes"]>0)
        need(p["path"].startswith("portable_alpha_quarry/v2/"+mid.lower()+"/") and p["path"].endswith(".zip"));by[(l,mid)]=p
    need({m for l,m in by if l==1}==set(IDS) and {m for l,m in by if l==2}==set(IDS) and {m for l,m in by if l==3}==set(IDS)-BLOCKED and {m for l,m in by if l==4}==NEW)
    for (l,m),p in by.items():
        if l>1:need(p["parent"]==by[(l-1,m)]["head"] and p["pr"]==by[(l-1,m)]["pr"])
    need(pre["main"]==MAIN and pre["count"]==751 and pre["conf"]==[] and pre["mainConf"]==[] and len(pre["counts"])==21 and sorted(pre["mainFiles"].values())==[118,132])
    need(sum(r["count"] for r in pre["counts"])==751 and all(r["count"]==r["add"] for r in pre["counts"]))
    refs={r["pr"]:r["head"] for r in pre["counts"]};need(len(refs)==21 and refs[133]==PHYSICAL["head"] and refs[135]==PARENT)
    latest={}
    for mid in IDS:
        l=max(l for l,m in by if m==mid);p=by[(l,mid)];need(refs[p["pr"]]==p["head"]);latest[mid]=p
    obs=x["observations"];need([v["id"] for v in obs]==sorted(OBS))
    covered=set();calls=0
    for r in obs:
        mid=r["id"];cover,count=OBS[mid];k="evidence/"+mid+".md"
        need(r["covers"]==cover and r["reported_cli_invocations"]==count and r["status"]=="accepted" and r["evidence_path"]==k and r["evidence_sha256"]==digest(f[k]) and r["evidence_bytes"]==len(f[k]))
        need(not covered.intersection(cover));covered.update(cover);calls+=count
    need(calls==52 and x["reported_cli_invocations_sum"]==calls and x["observation_count"]==6 and covered==NEW|{"AQ16"})
    dis=x["dispositions"];need([r["mission"] for r in dis]==IDS)
    for r in dis:
        p=latest[r["mission"]];need(r["head"]==p["head"] and r["pr"]==p["pr"] and r["status"]==("accepted_observation" if r["mission"] in covered else "unchanged"))
    m=parse(f["MANIFEST.json"]);need(m["mission"]=="AQ20-V2-ACCEPTANCE6" and m["parent"]==PARENT)
    paths=set()
    for r in m["files"]:
        k=r["path"];need(k not in paths and k in f and len(f[k])==r["bytes"] and digest(f[k])==r["sha256"]);paths.add(k)
    need(paths==wanted-{"MANIFEST.json","SHA256SUMS"})
    return {"status":"receipt_consistent","observations":6,"covered_missions":sorted(covered),"unchanged_missions":sorted(set(IDS)-covered),"reported_cli_invocations_sum":calls,"prior_source_pins":60,"prior_logical_paths":616,"preflight_additions":751,"runtime_replayed":False}
def main():
    try:
        need(len(sys.argv)==2)
        print(json.dumps(verify(sys.stdin.buffer.read(MAX+1),sys.argv[1]),sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,UnicodeError,zipfile.BadZipFile,RuntimeError,OSError,RecursionError,AttributeError):print('{"error":"invalid_receipt"}');return 2
if __name__=="__main__":sys.exit(main())
