"""Static physical custody of 19 exact V3-B original source ZIPs. No archived code execution."""
import hashlib,io,json,pathlib,re,stat,sys,tempfile,zipfile
HERE=pathlib.Path(__file__).resolve().parent
PREFIX="portable_alpha_quarry/v2/"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,code):
    if not ok:raise ValueError(code)
def safe(name):
    need(isinstance(name,str) and name and re.fullmatch(r"[A-Za-z0-9._/-]+",name) and all(x not in ("",".","..") for x in name.split("/")),"unsafe_path")
    return name
def check_paths(paths):
    seen=set()
    for p in paths:
        k=safe(p).casefold()
        need(k not in seen,"path_collision");seen.add(k)
    for p in seen:
        parts=p.split("/")
        need(all("/".join(parts[:i]) not in seen for i in range(1,len(parts))),"prefix_collision")
def verify_archive(spec,raw):
    need(len(raw)==spec["bytes"] and sha(raw)==spec["sha256"],"archive_pin")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist();names=z.namelist();check_paths(names)
        need(len(names)==spec["members"] and len(names)<=100 and z.testzip() is None,"archive_members")
        need(sum(i.file_size for i in infos)<=4*1024*1024,"archive_uncompressed_limit")
        for i in infos:
            need(not i.is_dir() and not stat.S_ISLNK(i.external_attr>>16),"nonregular_member")
        data={n:z.read(n) for n in names}
    checks={}
    for line in data["SHA256SUMS"].decode().splitlines():
        parts=line.split(None,1);need(len(parts)==2,"checksum_format")
        h,n=parts;need(n not in checks and n in data and h==sha(data[n]),"member_checksum");checks[n]=h
    need(set(checks)==set(data)-{"SHA256SUMS"},"checksum_coverage")
    manifest=json.loads(data["MANIFEST.json"])
    listed=manifest.get("files",manifest.get("members"))
    if isinstance(listed,dict):
        listing=listed
    else:
        need(isinstance(listed,list),"manifest_schema")
        listing={x["path"]:x for x in listed};need(len(listing)==len(listed),"manifest_duplicate")
    need(set(listing)==set(data)-{"MANIFEST.json","SHA256SUMS"},"manifest_coverage")
    for n,m in listing.items():
        need(m["bytes"]==len(data[n]) and m["sha256"]==sha(data[n]),"manifest_pin")
    return data
def run():
    pins=json.loads((HERE/"SOURCE-PINS.json").read_bytes())
    sources=pins["sources"];need(pins["pending"]==[] and [s["id"] for s in sources]==list(range(1,20)),"mission_scope")
    prior=next(p for p in pins["previous"] if p["key"]=="physical_r4")
    proof=(HERE/"prior"/"physical-r4-proof.zip").read_bytes()
    need(len(proof)==prior["bytes"] and sha(proof)==prior["sha256"],"prior_physical_proof_pin")
    with zipfile.ZipFile(io.BytesIO(proof)) as z:
        need(z.testzip() is None,"prior_proof_crc")
        old=json.loads(z.read("physical_receipt.json"))
    need(old["outer_sha256"]==next(p["sha256"] for p in pins["previous"] if p["key"]=="revision4"),"prior_source_identity")
    prior_paths=[p["path"] for p in old["files"]];need(len(prior_paths)==616 and sum(old["package_counts"])==60,"prior_counts")
    a=pins["previous_A"];p=HERE/"prior"
    a_manifest=(p/"prior-A-MANIFEST.json").read_bytes()
    a_custody=(p/"prior-A-SOURCE-CUSTODY.json").read_bytes()
    a_pins=(p/"prior-A-SOURCE-PINS.json").read_bytes()
    a_vertical=(p/"prior-A-VERTICAL-ACCEPTANCE.json").read_bytes()
    need(a["remote_byte_identical_to_prior_verified_copy"] is True and sha(a_manifest)==a["manifest_sha256"] and sha(a_custody)==a["custody_sha256"] and sha(a_pins)==a["pins_sha256"] and sha(a_vertical)==a["vertical_sha256"],"prior_A_pins")
    manifestA=json.loads(a_manifest)
    for name,b in (("SOURCE-CUSTODY.json",a_custody),("SOURCE-PINS.json",a_pins),("VERTICAL-ACCEPTANCE.json",a_vertical)):
        q=manifestA["files"][name];need(q["bytes"]==len(b) and q["sha256"]==sha(b),"prior_A_manifest")
    ar=json.loads(a_custody)
    need(ar["prior_logical_paths"]==616 and ar["new_source_packages"]==19 and ar["new_logical_paths"]==228 and ar["cumulative_source_packages"]==79 and ar["cumulative_logical_paths"]==844 and ar["prior_source_reference_sha256"]==old["outer_sha256"],"prior_A_counts")
    ap=[f["path"] for package in ar["packages"] for f in package["files"]]
    need(len(ap)==228,"prior_A_index")
    prior_paths+=ap;prior_count=79
    check_paths(prior_paths)
    need(all(p["exact"] is True and p["actual_sha256"]==p["sha256"] and p["hashed_bytes"]==p["bytes"] for p in pins["previous"]),"prior_reference_receipts")
    entries=[];new_paths=[];new_count=0;new_bytes=0
    with tempfile.TemporaryDirectory(prefix="aq20-v3-physical-") as t:
        restore=pathlib.Path(t)
        for spec in sources:
            raw=(HERE/"originals"/spec["name"]).read_bytes()
            need(spec["path"].startswith(PREFIX+f"aq{spec['id']:02d}/v3/") and spec["path"].endswith("/"+spec["name"]) and len(spec["path"].split("/"))==6,"source_path_scope")
            files=verify_archive(spec,raw)
            mapped={spec["path"]:raw}
            base=spec["path"].rsplit("/",1)[0]
            for n,b in files.items():mapped[base+"/"+n]=b
            rows=[]
            for path,b in sorted(mapped.items()):
                p=restore/safe(path);need(not p.exists(),"physical_collision");p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
                need(p.read_bytes()==b,"physical_readback");new_paths.append(path);new_bytes+=len(b)
                rows.append({"path":path,"sha256":sha(b),"bytes":len(b)})
            new_count+=len(files)
            entries.append({"mission":f"AQ{spec['id']:02d}","pr":spec["pr"],"head":spec["commit"],"path":spec["path"],
                            "zip_bytes":len(raw),"zip_sha256":sha(raw),"nested_members":len(files),"files":rows})
        check_paths(prior_paths+new_paths)
        need(len(list(p for p in restore.rglob("*") if p.is_file()))==len(new_paths),"physical_file_count")
    return {"schema":"AQ20-V3-B-frozen-custody-1","new_source_packages":len(entries),"new_nested_members":new_count,
            "new_logical_paths":len(new_paths),"new_restored_bytes":new_bytes,"prior_logical_paths":len(prior_paths),
            "prior_source_packages":prior_count,"cumulative_logical_paths":len(prior_paths)+len(new_paths),
            "cumulative_source_packages":prior_count+len(entries),"collisions":[],"packages":entries,
            "prior_source_reference_sha256":old["outer_sha256"],"prior_physical_proof_sha256":sha(proof),
            "prior_reference_receipts":pins["previous"],"previous_A_reference":a,"prior_replay_scope":"Prior A remote archive byte-identical to previous verified copy, prior A manifest and physical custody plus revision4 historical physical proof index checked. No prior source physically replayed again.",
            "execution_scope":"New source archives physically restored and checked only; no candidate code executed by this custody checker."}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
