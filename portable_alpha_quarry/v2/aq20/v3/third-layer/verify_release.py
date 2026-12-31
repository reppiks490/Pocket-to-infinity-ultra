"""Static physical custody of 19 exact V3-C original source ZIPs. No archived code execution."""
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
        need(m.get("bytes",m.get("size"))==len(data[n]) and m["sha256"]==sha(data[n]),"manifest_pin")
    return data
def read_layer(pins,prefix,letter,manifest_sha,custody_sha,pins_sha,vertical_sha,vertical_name):
    p=HERE/"prior";m=(p/(prefix+"MANIFEST.json")).read_bytes();c=(p/(prefix+"SOURCE-CUSTODY.json")).read_bytes();i=(p/(prefix+"SOURCE-PINS.json")).read_bytes();v=(p/(prefix+vertical_name)).read_bytes()
    need([sha(x) for x in (m,c,i,v)]==[manifest_sha,custody_sha,pins_sha,vertical_sha],"prior_"+letter+"_pin")
    manifest=json.loads(m)
    for name,data in (("SOURCE-CUSTODY.json",c),("SOURCE-PINS.json",i),(vertical_name,v)):
        spec=manifest["files"][name];need(spec["bytes"]==len(data) and spec["sha256"]==sha(data),"prior_"+letter+"_manifest")
    return json.loads(c),json.loads(i)
def run():
    pins=json.loads((HERE/"SOURCE-PINS.json").read_bytes());sources=pins["sources"]
    need(pins["pending"]==[] and [s["id"] for s in sources]==list(range(1,20)),"mission_scope")
    prior_b=pins["previous_B"];need(prior_b["remote_byte_identical_to_prior_verified_copy"] is True,"prior_B_reference")
    b,bi=read_layer(pins,"previous-B-","B",prior_b["manifest_sha256"],prior_b["custody_sha256"],prior_b["pins_sha256"],prior_b["vertical_sha256"],"VERTICAL-DATA-ACCEPTANCE.json")
    need(b["prior_logical_paths"]==844 and b["new_logical_paths"]==236 and b["new_source_packages"]==19 and b["cumulative_logical_paths"]==1080 and b["cumulative_source_packages"]==98 and b["collisions"]==[],"prior_B_counts")
    prior_a=bi["previous_A"];need(prior_a["remote_byte_identical_to_prior_verified_copy"] is True,"prior_A_reference")
    a,ai=read_layer(pins,"previous-A-","A",prior_a["manifest_sha256"],prior_a["custody_sha256"],prior_a["pins_sha256"],prior_a["vertical_sha256"],"VERTICAL-ACCEPTANCE.json")
    need(a["prior_logical_paths"]==616 and a["new_source_packages"]==19 and a["new_logical_paths"]==228 and a["cumulative_source_packages"]==79 and a["cumulative_logical_paths"]==844 and a["collisions"]==[],"prior_A_counts")
    need(b["previous_A_reference"]==prior_a,"previous_A_reference_mismatch")
    old_ref=next(s for s in bi["previous"] if s["key"]=="physical_r4")
    proof=(HERE/"prior"/"physical-r4-proof.zip").read_bytes()
    need(len(proof)==old_ref["bytes"] and sha(proof)==old_ref["sha256"]==b["prior_physical_proof_sha256"],"prior_physical_proof_pin")
    with zipfile.ZipFile(io.BytesIO(proof)) as z:
        need(z.testzip() is None,"prior_proof_crc");old=json.loads(z.read("physical_receipt.json"))
    need(old["outer_sha256"]==next(s["sha256"] for s in bi["previous"] if s["key"]=="revision4")==a["prior_source_reference_sha256"]==b["prior_source_reference_sha256"],"prior_source_identity")
    need(all(s["exact"] is True and s["actual_sha256"]==s["sha256"] and s["hashed_bytes"]==s["bytes"] for s in bi["previous"]),"prior_reference_receipts")
    old_paths=[r["path"] for r in old["files"]]
    ap=[f["path"] for package in a["packages"] for f in package["files"]];bp=[f["path"] for package in b["packages"] for f in package["files"]]
    need(len(old_paths)==616 and sum(old["package_counts"])==60 and len(ap)==228 and len(bp)==236,"prior_index_counts")
    prior_paths=old_paths+ap+bp;check_paths(prior_paths)
    entries=[];new_paths=[];new_count=0;new_bytes=0
    with tempfile.TemporaryDirectory(prefix="aq20-v3-c-physical-") as t:
        restore=pathlib.Path(t)
        for spec in sources:
            raw=(HERE/"originals"/spec["name"]).read_bytes()
            need(spec["path"].startswith(PREFIX+f"aq{spec['id']:02d}/v3/") and spec["path"].endswith("/"+spec["name"]) and len(spec["path"].split("/"))==6,"source_path_scope")
            files=verify_archive(spec,raw)
            mapped={spec["path"]:raw};base=spec["path"].rsplit("/",1)[0]
            for n,data in files.items():mapped[base+"/"+n]=data
            rows=[]
            for path,data in sorted(mapped.items()):
                p=restore/safe(path);need(not p.exists(),"physical_collision");p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
                need(p.read_bytes()==data,"physical_readback");new_paths.append(path);new_bytes+=len(data);rows.append({"path":path,"sha256":sha(data),"bytes":len(data)})
            new_count+=len(files)
            entries.append({"mission":f"AQ{spec['id']:02d}","pr":spec["pr"],"head":spec["commit"],"path":spec["path"],"zip_bytes":len(raw),"zip_sha256":sha(raw),"nested_members":len(files),"files":rows})
        check_paths(prior_paths+new_paths)
        need(len(list(p for p in restore.rglob("*") if p.is_file()))==len(new_paths),"physical_file_count")
    # Separate exact vertical acceptance package, not an original source member count.
    vert=pins["vertical"];raw=(HERE/"vertical-original"/vert["name"]).read_bytes();vfiles=verify_archive(vert,raw)
    for mid,names in ((3,("gap_closure.py","pinned_csvqa.py","pinned_recovery_preview.py","pinned_split_custody.py")),(2,("profile_evidence.py",))):
        src=next(s for s in sources if s["id"]==mid)
        source_files=verify_archive(src,(HERE/"originals"/src["name"]).read_bytes())
        need(all(source_files[name]==vfiles[name] for name in names),"vertical_producer_original_mismatch")
    receipt=(HERE/"VERTICAL-PHYSICAL-REPLAY.json").read_bytes()
    need(sha(receipt)==vert["physical_receipt_sha256"],"vertical_replay_pin")
    vr=json.loads(receipt);need(vr["exact_stdout_sha256"]==sha(vfiles["expected.json"]) and vr["test_methods_passed"]==6 and vr["physical_members"]==len(vfiles) and vr["source_zip_sha256"]==sha(raw) and vr["producer_calls_normal_and_tests"]==30,"vertical_replay_identity")
    need(vr["physical_extract_and_member_hashes"] is True,"vertical_physical_replay")
    return {"schema":"AQ20-V3-C-frozen-custody-1","new_source_packages":len(entries),"new_nested_members":new_count,"new_logical_paths":len(new_paths),"new_restored_bytes":new_bytes,"prior_logical_paths":len(prior_paths),"prior_source_packages":98,"cumulative_logical_paths":len(prior_paths)+len(new_paths),"cumulative_source_packages":98+len(entries),"collisions":[],"packages":entries,"prior_source_reference_sha256":old["outer_sha256"],"prior_physical_proof_sha256":sha(proof),"prior_reference_receipts":bi["previous"],"previous_A_reference":prior_a,"previous_B_reference":prior_b,"vertical":{**vert,"nested_members":len(vfiles)},"vertical_receipt_not_counted_as_original":True,"prior_replay_scope":"Exact prior B outer bytes freshly checked against earlier byte-verified copy. Prior A/B manifest/custody/receipt indexes and revision4 physical proof checked; prior sources not re-extracted and no prior test credit.","execution_scope":"New source archive bytes only physically restored by custody checker; no candidate archive code executed here. Separate fixed vertical physical replay receipt preserves actual acceptance."}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,separators=(",",":")))
