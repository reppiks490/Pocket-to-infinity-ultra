"""Third additive source custody layer; no archive execution except fixed reviewed checker."""
import hashlib,json,pathlib,re,sys,zipfile
PIN_SHA="5027bc0068ca527ad8f72b8dfb5e726b687b470d0345806f9f6ac73cf8c92885"
REV2={"head":"59e7bc180e62ffaf72171a70e9847070f2142f9e","sha256":"3f61c4bb8558ed696c324be340914f0bcf70ffaedf38f9e8b2121c94a9eb0149","bytes":438229,"bundle_path":"base/AQ20-V2-revision2-source.zip"}
ORIGINAL={"head":"2c6fb86c9d20bc91b901e215bb23365ede4477e4","sha256":"6c340d3061ed865020b2845de278102d60dc3db97654957fd53bc516e97e5b0f","bytes":190715,"nested_path":"base/AQ20-V2-source.zip"}
BLOCKED={"AQ07","AQ14","AQ19"}
IDS=["AQ%02d"%i for i in range(1,20)]
LIMIT=8*1024*1024
def digest(b):return hashlib.sha256(b).hexdigest()
def need(ok,reason):
    if not ok:raise ValueError(reason)
def load():
    if "PIN" in globals():raw=PIN.encode()
    else:
        with pathlib.Path(__file__).with_name("layer2_checker.py").open("rb") as f:raw=f.read(32769)
    need(len(raw)<=32768 and digest(raw)==PIN_SHA,"checker_pin")
    scope={"__name__":"reviewed_layer2"};exec(compile(raw,"layer2_checker.py","exec"),scope)
    return scope
def check(raw,expected):
    need(type(expected) is str and re.fullmatch("[0-9a-f]{64}",expected) and digest(raw)==expected,"outer_pin")
    q=load();f=q["archive"](raw);q["checksums"](f)
    need(digest(f["layer2_checker.py"])==PIN_SHA,"embedded_checker_pin")
    m=q["parse"](f["LAYER_MANIFEST.json"])
    need(m.get("format")=="alpha-quarry-v2-layer-3" and m.get("revision2")==REV2 and m.get("original")==ORIGINAL,"prior_manifest_pin")
    need(type(m.get("as_of_utc")) is str and re.fullmatch(r"2026-12-31T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",m["as_of_utc"]),"as_of")
    rev=f[REV2["bundle_path"]];q["pinned"](rev,REV2);v2=q["check"](rev,REV2["sha256"])
    need(len(v2["base_packages"])==19 and len(v2["deltas"])==19 and not v2["pending"],"revision2_incomplete")
    rf=q["archive"](rev);rm=q["parse"](rf["LAYER_MANIFEST.json"])
    first=rf[ORIGINAL["nested_path"]];q["pinned"](first,ORIGINAL)
    paths=set();orig_receipts,orig=q["verify_base"](first,paths)
    known=[v[1] for v in orig.values()]
    prev={}
    for row in rm["deltas"]:
        p=row["path"];data=rf[row["bundle_path"]];prev[row["mission"]]=row;known.append(data)
        # Reconstruct already verified prior logical paths; extension never overlays.
        q["register"](paths,p)
        for k in q["source_members"](data):q["register"](paths,p.rsplit("/",1)[0]+"/"+k)
    need(len(paths)==v2["logical_paths"],"prior_path_count")
    rows=m["deltas"];pending=m["pending"];mids=[x["mission"] for x in rows];pm=[x["mission"] for x in pending]
    need(mids==sorted(set(mids)) and pm==sorted(set(pm)) and set(mids).isdisjoint(pm) and set(mids+pm)==set(IDS),"layer_coverage")
    need(BLOCKED<=set(pm),"blocked_mission")
    for p in pending:
        need(p.get("reason") in ("coordination_claim_denied","not_verified_at_snapshot") and ((p["mission"] in BLOCKED)==(p["reason"]=="coordination_claim_denied")),"pending_reason")
    required={REV2["bundle_path"],"LAYER_MANIFEST.json","layer3_checker.py","layer2_checker.py","test_layer3.py","README.md","HANDOFF.md","SHA256SUMS"}|{"deltas/"+mid+".zip" for mid in mids}
    need(set(f)==required,"layer_members")
    receipts=[]
    for row in rows:
        mid=row["mission"];old=prev[mid]
        need(row.get("pr")==old["pr"] and row.get("parent")==old["head"] and type(row.get("head")) is str and re.fullmatch("[0-9a-f]{40}",row["head"]) and row["head"]!=row["parent"],"delta_identity")
        p=row["path"];prefix="portable_alpha_quarry/v2/"+mid.lower()+"/"
        need(type(p) is str and p.startswith(prefix) and p.endswith(".zip") and len(p.split("/"))==5 and q["safe"](p) and row.get("bundle_path")=="deltas/"+mid+".zip","delta_path")
        need(type(row.get("prior_test_report")) is str and bool(row["prior_test_report"]),"test_provenance")
        data=f[row["bundle_path"]];q["pinned"](data,row);sf=q["source_members"](data)
        dm=q["parse"](sf["MANIFEST.json"])
        need(type(dm.get("mission")) is str and dm["mission"].startswith(mid+"-V2") and dm.get("parent",dm.get("base_head",dm.get("starting_commit")))==row["parent"],"delta_manifest_identity")
        entries=dm.get("files",dm.get("source_files"))
        if type(entries) is dict:entries=[{"path":k,**v} for k,v in entries.items()]
        need(type(entries) is list,"delta_manifest_shape")
        got=set()
        for entry in entries:
            k=entry.get("path",entry.get("name"));size=entry.get("bytes",entry.get("size_bytes",entry.get("size")))
            need(k in sf and k not in got and type(size) is int and size==len(sf[k]) and entry.get("sha256")==digest(sf[k]),"delta_manifest_member")
            got.add(k)
        need(got==set(sf)-{"MANIFEST.json","SHA256SUMS"},"delta_manifest_cover")
        folder=p.rsplit("/",1)[0]+"/";q["register"](paths,p)
        for k,v in sf.items():
            q["register"](paths,folder+k)
            if k.endswith(".zip"):need(any(v==b for b in known),"unknown_embedded_zip")
        receipts.append({"mission":mid,"members":len(sf),"bytes":len(data),"sha256":digest(data)})
    return {"status":"custody_verified","original_packages":v2["base_packages"],"revision2_packages":v2["deltas"],"third_packages":receipts,"pending":pending,"logical_paths":len(paths),"runtime_claim":"none; prior exact test receipts only, no extraction or dispatch"}
def build(f):
    return load()["build"](f)
def main():
    try:
        need(len(sys.argv)==3,"usage")
        if sys.argv[1]=="-":raw=sys.stdin.buffer.read(LIMIT+1)
        else:
            with open(sys.argv[1],"rb") as f:raw=f.read(LIMIT+1)
        print(json.dumps(check(raw,sys.argv[2]),sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,OSError,zipfile.BadZipFile,RuntimeError,RecursionError):
        print('{"error":"invalid_layer"}');return 2
if __name__=="__main__":sys.exit(main())
