"""Revision4 additive source custody; exact prior source/acceptance evidence kept separate."""
import hashlib,io,json,pathlib,re,sys,zipfile
PINS={"layer3_checker.py":"2cb2d32a61defe34e7be742e639e95731e1625f1070de96146669689cbe24c35","layer2_checker.py":"5027bc0068ca527ad8f72b8dfb5e726b687b470d0345806f9f6ac73cf8c92885","check_receipt.py":"0f925ecad5cc6779f06ce55a617b6403206f58ad19bb4a57845a90814a99b206"}
REV3={"head":"1081b5453379ba2c7213b613e1c5e81f661deb53","sha256":"c4f2a84b26bde6492c8e2c9d35e9aa6ab843f9df50ecaf106f27c7a0c8106fd1","bytes":673300,"bundle_path":"base/AQ20-V2-revision3-source.zip"}
ACCEPT={"head":"fde13f3aafd94f2833e0ce356f70afc75ac1ae2e","sha256":"c85a60c14594dd812baeb313ecc3aa4d6a9cfbbc87b46ea879619ce76805e383","bytes":50237,"bundle_path":"evidence/AQ20-V2-acceptance4-receipt.zip"}
IDS=["AQ%02d"%i for i in range(1,20)]
BLOCKED={"AQ07","AQ14","AQ19"}
LIMIT=8*1024*1024
def digest(b):return hashlib.sha256(b).hexdigest()
def need(ok,reason):
    if not ok:raise ValueError(reason)
def deps():
    if "DEPS" in globals():f={k:v.encode() for k,v in DEPS.items()}
    else:
        p=pathlib.Path(__file__).resolve().parent;f={}
        for k in PINS:
            with (p/k).open("rb") as z:f[k]=z.read(32769)
    need(set(f)==set(PINS) and all(len(f[k])<=32768 and digest(f[k])==v for k,v in PINS.items()),"checker_pin")
    scopes={}
    for k,b in f.items():
        ns={"__name__":"reviewed_"+k[:-3],"PIN":f["layer2_checker.py"].decode()}
        exec(compile(b,k,"exec"),ns);scopes[k]=ns
    return scopes
def verify(raw,expected):
    need(type(expected) is str and re.fullmatch("[0-9a-f]{64}",expected) and digest(raw)==expected,"outer_pin")
    n=deps();q=n["layer2_checker.py"];t=n["layer3_checker.py"];a=n["check_receipt.py"]
    f=q["archive"](raw,limit=LIMIT);q["checksums"](f)
    need(all(digest(f[k])==v for k,v in PINS.items()),"embedded_checker_pin")
    m=q["parse"](f["LAYER_MANIFEST.json"])
    need(m.get("format")=="alpha-quarry-v2-layer-4" and m.get("scheduled_cycle")==5 and m.get("revision3")==REV3 and m.get("acceptance4")==ACCEPT,"prior_pin")
    need(type(m.get("as_of_utc")) is str and re.fullmatch(r"2026-12-31T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",m["as_of_utc"]),"as_of")
    rev=f[REV3["bundle_path"]];acc=f[ACCEPT["bundle_path"]]
    q["pinned"](rev,REV3);q["pinned"](acc,ACCEPT)
    prior=t["check"](rev,REV3["sha256"]);receipt=a["verify"](acc,ACCEPT["sha256"])
    need(len(prior["original_packages"])==19 and len(prior["revision2_packages"])==19 and len(prior["third_packages"])==16 and {x["mission"] for x in prior["pending"]}==BLOCKED,"prior_source_count")
    need(receipt["accepted"]==19 and not receipt["pending"] and receipt["prior_source_pins"]==54 and not receipt["runtime_replayed"],"acceptance_receipt")
    # Recreate the exact prior module logical path set. Receipt evidence is separate.
    rf=q["archive"](rev);rm=q["parse"](rf["LAYER_MANIFEST.json"])
    rev2=rf[rm["revision2"]["bundle_path"]];r2f=q["archive"](rev2);r2m=q["parse"](r2f["LAYER_MANIFEST.json"])
    first=r2f[r2m["base"]["bundle_path"]];paths=set();orig_receipts,orig=q["verify_base"](first,paths)
    known=[v[1] for v in orig.values()];previous={}
    for archive,manifest in ((r2f,r2m),(rf,rm)):
        for row in manifest["deltas"]:
            p=row["path"];data=archive[row["bundle_path"]];previous[row["mission"]]=row;known.append(data)
            q["register"](paths,p)
            for k in q["source_members"](data):q["register"](paths,p.rsplit("/",1)[0]+"/"+k)
    need(len(paths)==prior["logical_paths"],"prior_path_count")
    rows=m["deltas"];mids=[x["mission"] for x in rows];dis=m["dispositions"]
    need(mids==sorted(set(mids)) and [x["mission"] for x in dis]==IDS and m.get("prior_third_pending")==sorted(BLOCKED),"dispositions")
    for x in dis:
        mid=x["mission"];status=x["status"];need(status in ("new_source","unchanged","review_in_progress") and (status=="new_source")== (mid in mids),"disposition_status")
        need(mid not in BLOCKED or status=="unchanged","prior_blocked_scope")
    required={REV3["bundle_path"],ACCEPT["bundle_path"],"LAYER_MANIFEST.json","layer4_checker.py","test_layer4.py","README.md","HANDOFF.md","SHA256SUMS"}|set(PINS)|{"deltas/"+mid+".zip" for mid in mids}
    need(set(f)==required,"layer_members")
    result=[]
    for row in rows:
        mid=row["mission"];old=previous[mid]
        need(row.get("pr")==old["pr"] and row.get("parent")==old["head"] and type(row.get("head")) is str and re.fullmatch("[0-9a-f]{40}",row["head"]) and row["head"]!=row["parent"],"delta_identity")
        p=row["path"];prefix="portable_alpha_quarry/v2/"+mid.lower()+"/"
        need(type(p) is str and p.startswith(prefix) and p.endswith(".zip") and len(p.split("/"))==5 and q["safe"](p) and row.get("bundle_path")=="deltas/"+mid+".zip","delta_path")
        need(type(row.get("prior_test_report")) is str and bool(row["prior_test_report"]),"test_provenance")
        data=f[row["bundle_path"]];q["pinned"](data,row);sf=q["source_members"](data);dm=q["parse"](sf["MANIFEST.json"])
        need(type(dm.get("mission")) is str and dm["mission"].startswith(mid+"-V2") and dm.get("parent",dm.get("base_head",dm.get("starting_commit")))==row["parent"],"delta_manifest_identity")
        entries=dm.get("files",dm.get("source_files"))
        if type(entries) is dict:entries=[{"path":k,**v} for k,v in entries.items()]
        need(type(entries) is list,"delta_manifest_shape");seen=set()
        for e in entries:
            k=e.get("path",e.get("name"));size=e.get("bytes",e.get("size_bytes",e.get("size")))
            need(k in sf and k not in seen and type(size) is int and size==len(sf[k]) and digest(sf[k])==e.get("sha256"),"delta_manifest_member")
            seen.add(k)
        need(seen==set(sf)-{"MANIFEST.json","SHA256SUMS"},"delta_manifest_cover")
        q["register"](paths,p)
        for k,v in sf.items():
            q["register"](paths,p.rsplit("/",1)[0]+"/"+k)
            if k.endswith(".zip"):need(any(v==b for b in known),"unknown_embedded_zip")
        result.append({"mission":mid,"members":len(sf),"bytes":len(data),"sha256":digest(data)})
    return {"status":"custody_verified","previous_source_packages":54,"new_source_packages":result,"total_source_packages":54+len(result),"acceptance_receipts":1,"accepted_prior_stacks":19,"prior_third_pending":sorted(BLOCKED),"unchanged":[x["mission"] for x in dis if x["status"]=="unchanged"],"review_in_progress":[x["mission"] for x in dis if x["status"]=="review_in_progress"],"logical_paths":len(paths),"runtime_claim":"none; no module execution, extraction or integration"}
def build(f):
    need("SHA256SUMS" not in f,"duplicate_checksums")
    f=dict(f);f["SHA256SUMS"]="".join(digest(f[k])+"  "+k+"\n" for k in sorted(f)).encode()
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(f.items()):
            q=zipfile.ZipInfo(k,(2026,12,31,0,0,0));q.compress_type=zipfile.ZIP_DEFLATED;q.create_system=3;q.external_attr=0o100644<<16
            z.writestr(q,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return b.getvalue()
def main():
    try:
        need(len(sys.argv)==3,"usage")
        if sys.argv[1]=="-":raw=sys.stdin.buffer.read(LIMIT+1)
        else:
            with open(sys.argv[1],"rb") as f:raw=f.read(LIMIT+1)
        print(json.dumps(verify(raw,sys.argv[2]),sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,OSError,zipfile.BadZipFile,RuntimeError,RecursionError,AttributeError):
        print('{"error":"invalid_layer"}');return 2
if __name__=="__main__":sys.exit(main())
