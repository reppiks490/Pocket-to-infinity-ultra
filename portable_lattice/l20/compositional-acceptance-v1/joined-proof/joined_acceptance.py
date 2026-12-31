"""Fixed V3 joined verification; never execute input-selected code or prior archives."""
import hashlib,json,os,re,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath

HERE=Path(__file__).resolve().parent
PREFIX="portable_lattice/l20/compositional-acceptance-v1/"
ALL_FAMILIES={f"L{i:02}" for i in range(1,20)}
# Only explicitly authorized, immutable V3 slice source ZIPs.
PINS={
 "A":dict(commit="13d247a8d58dbd1e09e4e170fabd7dd36b1cf2f9",bytes=39829,sha256="a1e7309d42d8beb690c755686726a80534b0ecbc96e1bdeb631267b23cea4e78",git_blob="66dfe6fbac349dd225d3d7e1895520c83a54c413",folder="",families=["L16","L15","L01","L06","L13","L14"]),
 "B":dict(commit="e3921482988a8b306f1ea1b53c1d0bfa92fe38be",bytes=30608,sha256="13e29e274ae199450b1d599cc2dbea7a165e0b0a365e9eb941db7702560dd536",git_blob="74315a06b2c1c7ad60a90b8ff61ecb01230dff8a",folder="slice-b/",families=["L08","L07","L02"]),
 "C":dict(commit="67ae66fb6044374fb61348f6f8cfa0239bca64db",bytes=48940,sha256="79e122fbabaa458fcbc55951535964cfc9a709367062ba85337f0190618deb17",git_blob="1ca7b1a7df99388fc5941ee08cb38065b7318a75",folder="slice-c/",families=["L04","L05","L17","L18"]),
 "D":dict(commit="f3ae34fcf15ad78a675ebcc76791510429c9b647",bytes=55950,sha256="126754490c26d274c4ac5f6f1c4112e08ddbaf7791277a2da9e1f715ad67d693",git_blob="5ca7d5a5abbd154fdaeda20da30c8f2724ed0e31",folder="slice-d/",families=["L03","L09","L19"]),
 "E":dict(commit="b0c3dc2ae931dbab1cc627f6dafe8769154c5f0a",bytes=42956,sha256="53b8cde44c747c97bf586278ff6aa9c9fa97ecafec2ee8a969aa7f33375b79a7",git_blob="bccc9d6f4c4d5b0fab5dd7c3c23434ee6bc82306",folder="slice-e/",families=["L10","L12","L11"]),
}
MAX_ZIP=4*1024*1024
MAX_FILES=300
MAX_MEMBER=4*1024*1024
MAX_UNPACKED=32*1024*1024
EXPECTED_ORDER=("A","B","C","D","E")
HEX=re.compile(r"[0-9a-f]{64}\Z")

def require(ok,message="joined integrity invariant"):
    if not ok:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def canon(v,ascii_=True):return json.dumps(v,sort_keys=True,ensure_ascii=ascii_,separators=(",",":"),allow_nan=False).encode("utf-8")
def pairs(xs):
    d={}
    for k,v in xs:
        require(k not in d,"duplicate JSON key");d[k]=v
    return d
def parse(b):return json.loads(b.decode("utf-8","strict"),object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
def _safe(n):
    p=PurePosixPath(n)
    require(n and n==p.as_posix() and not p.is_absolute() and "\\" not in n and all(c not in ("",".","..") for c in p.parts),"unsafe archive path")
    require(n=="SHA256SUMS" or n.startswith("portable_lattice/"),"unapproved archive root")
    require(p.name=="SHA256SUMS" or p.suffix in (".py",".json",".md",".txt"),"unapproved archive member")
    require("__pycache__" not in p.parts and not any(c.startswith(".") for c in p.parts),"unapproved hidden path")
def fingerprint(files):return {p:dict(bytes=len(b),sha256=sha(b),git_blob=blob(b)) for p,b in sorted(files.items())}
def archive_files(path,pin):
    require(type(pin["bytes"]) is int and 0<pin["bytes"]<=MAX_ZIP,"archive size limit")
    with path.open("rb") as f:raw=f.read(pin["bytes"]+1)
    require(len(raw)==pin["bytes"] and sha(raw)==pin["sha256"] and blob(raw)==pin["git_blob"],"archive pin mismatch")
    # Work from the exact checked bytes, not a second path read.
    import io
    out={};total=0
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist();require(0<len(infos)<=MAX_FILES,"archive member bound")
        for i in infos:
            _safe(i.filename)
            mode=(i.external_attr>>16)&0o170000
            require(not i.is_dir() and mode in (0,stat.S_IFREG) and i.filename not in out and not (i.flag_bits&1),"nonregular/duplicate/encrypted member")
            total+=i.file_size
            require(i.file_size<=MAX_MEMBER and total<=MAX_UNPACKED,"unpacked size bound")
            out[i.filename]=z.read(i)  # zipfile checks CRC for every full member.
        require(z.testzip() is None,"CRC mismatch")
    manifests={p for p in out if PurePosixPath(p).name=="SHA256SUMS"}
    require(bool(manifests),"missing slice checksums")
    checked=set()
    for p in sorted(manifests):
        seen=set()
        for line in out[p].decode("utf-8","strict").splitlines():
            h,sep,n=line.partition("  ")
            require(bool(sep) and HEX.fullmatch(h) is not None and n in out and n not in seen and n!=p,"invalid slice manifest")
            require(sha(out[n])==h,"slice member digest mismatch")
            seen.add(n);checked.add(n)
    require(set(out)-manifests<=checked,"slice manifest incomplete")
    for p in sorted(out):
        if PurePosixPath(p).name=="PACKAGE_INDEX.json":
            index=parse(out[p])
            if type(index) is dict:entries=index["files"]
            else:
                require(type(index) is list,"invalid package index")
                entries={r["path"]:r for r in index}
                require(len(entries)==len(index),"duplicate indexed path")
            require(type(entries) is dict,"invalid package index")
            for n,v in entries.items():
                require(n in out and len(out[n])==v["bytes"] and sha(out[n])==v["sha256"] and blob(out[n])==v["git_blob"],"indexed member mismatch")
    return out

def join_members(slices):
    members={};owners={};collisions=[];segregated={}
    for s,files in slices:
        for p,b in sorted(files.items()):
            _safe(p)
            if p=="SHA256SUMS":
                require(s not in segregated,"duplicate root manifest");segregated[s]=b;continue
            if p in members:
                require(members[p]==b,"substantive source/path collision: "+p)
                collisions.append(dict(path=p,first_slice=owners[p],other_slice=s,sha256=sha(b)))
            else:members[p]=b;owners[p]=s
    return members,collisions,segregated

def install(root,files):
    for name,b in sorted(files.items()):
        _safe(name);p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(b)
def snapshot(root):
    files={};total=0
    for p in root.rglob("*"):
        require(not p.is_symlink(),"unexpected symlink in tree")
        if p.is_file():
            name=p.relative_to(root).as_posix();_safe(name)
            n=p.stat().st_size;total+=n
            require(n<=MAX_MEMBER and len(files)<5*MAX_FILES and total<=5*MAX_UNPACKED,"tree snapshot bound")
            with p.open("rb") as stream:b=stream.read(n+1)
            require(len(b)==n,"tree read changed")
            files[name]=b
        else:require(p.is_dir(),"unexpected nonregular tree path")
    return fingerprint(files)
def _run(root,s,payload):
    # s exclusively comes from fixed reviewed internal literal configuration.
    pin=PINS[s];script=PREFIX+pin["folder"]+"slice_"+s.lower()+".py"
    before=snapshot(root)
    e=subprocess.run([sys.executable,"-I","-B",str(root/script)],input=payload,capture_output=True,cwd=root,
                     timeout=45,env={"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"})
    require(snapshot(root)==before,"source tree changed during fixed execution")
    require(len(e.stdout)<=MAX_MEMBER and len(e.stderr)<=MAX_MEMBER,"CLI result bound")
    return e
def ledger(r,s,expected=None):
    if s in ("B","C"):
        fam=r["families"];count=r["family_count"]
    elif s=="D":
        fam=r["executed_families"];count=len(fam)
    else:
        cov=r["coverage"];fam=cov["executed_families"];count=cov["executed_count"]
        require(cov["portfolio_total"]==19 and set(cov["unexecuted_families"])==ALL_FAMILIES-set(fam),"coverage complement mismatch")
    require(type(fam) is list and len(fam)==len(set(fam))==count and set(fam)<=ALL_FAMILIES,"invalid family ledger")
    if expected is not None:require(fam==expected,"actual family list mismatch")
    return fam
def _positive_checks(s,r):
    fam=ledger(r,s,PINS[s]["families"])
    if s=="A":
        require(all(v is True for v in r["verification"].values()))
        stages=r["stages"];require(set(stages)=={"quarantine_before","quarantine_after","shape","project_before","project_after","schema","missingness","dictionary","inert_before","inert_before_decode","inert_after","inert_after_decode"})
        for v in stages.values():
            require(sha(canon(v["result"]))==v["result_sha256"])
            if v["output_disclosed"]:require(v["result_sha256"]==v["output_sha256"])
    if s=="B":
        require(r["status"]=="MERGE_PREVIEW_AVAILABLE" and r["preview"]["merge_available"] is True and r["prior_external"]["executed_here"] is False)
        require([v["stage"] for v in r["stages"]]==["L08-base","L08-left","L08-right","typed-projection-base","L07-base","typed-projection-left","L07-left","typed-projection-right","L07-right","L02-three-way","L07-merged"])
        for v in r["stages"]:require(sha(canon(v["receipt"],False))==v["output_sha256"])
    if s=="C":
        stages=r["stages"]
        require([v["stage"] for v in stages]==["L04-surface-selection","L05-anchored-chain","L05-anchored-chain","L05-anchored-chain","L17-declared-delta","L18-payload-derived-frontier"])
        require(r["selected"]==[dict(entity_id=s,revision_id="r-"+s) for s in ("a","b","c")] and len(r["payload_bindings"])==3)
        require(r["frontier"]==stages[-1]["receipt"] and r["frontier"]["maximum_compatible_sources"]==2 and r["frontier"]["tied_maximum_region_count"]==2)
        require(b"future-a" not in canon(r))
        for v in stages:require(sha(canon(v["receipt"]))==v["output_sha256"])
    if s=="D":
        require(r["observed_measurement_family_invoked"] is False and r["combined_score_available"] is False and r["physical_timestamp_inferred"] is False and r["physical_duration_inferred"] is False)
        require(r["dossier_request"]["frontier"]["request"] is None and r["dossier_request"]["frontier"]["receipt_sha256"] is None and r["dossier"]["machine"]["frontier"]["status"]=="unavailable_not_supplied")
        for item in ("capacity_receipt","uncertain_grid_receipt","dossier"):
            require(sha(canon(r[item]))==r[item+"_sha256"])
        require(sha(r["dossier"]["html"].encode())==r["dossier"]["html_sha256"] and sha(r["dossier"]["text"].encode())==r["dossier"]["text_sha256"])
        require(sha(r["supplement"]["html"].encode())==r["supplement"]["html_sha256"] and sha(r["supplement"]["text"].encode())==r["supplement"]["text_sha256"])
    if s=="E":
        require(r["status"]=="conditional_preview_available" and r["partition_preview"] is not None and r["hypothetical_eligible_rate_compatibility"] is not None)
        require(sha(canon(r["partition_preview"]))==r["receipts"]["partition_sha256"])
        require(r["actual_partition_change_performed"] is False and r["training_performed"] is False and r["eligibility_inferred"] is False)
    return fam

def run_slice(root,s):
    folder=root/(PREFIX+PINS[s]["folder"])
    raw=(folder/"example.json").read_bytes();expected=(folder/"example.expected.json").read_bytes()
    e=_run(root,s,raw)
    require(e.returncode==0 and not e.stderr and e.stdout==expected,"fixed positive fixture mismatch")
    result=parse(e.stdout);fam=_positive_checks(s,result)
    negative={};additional_positive=[]
    if s=="A":
        q=parse(raw);q["after_jsonl"]='{"x":{"a":1}}\n'
        payload=canon(q);e=_run(root,s,payload)
        require(e.returncode==2 and not e.stdout and parse(e.stderr)["error"]=="QUARANTINE_STRICT_REFUSAL","A strict refusal mismatch")
        negative=dict(kind="strict_refusal",input_sha256=sha(payload),stderr_sha256=sha(e.stderr),emitted_family_ledger=None,credited_families=[])
    if s=="B":
        q=parse(raw);q["right"][0]["value"]=99;payload=canon(q)
        e=_run(root,s,payload);require(e.returncode==0 and not e.stderr,"B withheld call failed")
        w=parse(e.stdout);require(w["status"]=="CONFLICT_WITHHELD" and w["preview"]["merged_rows"] is None and w["preview"]["merged_verification"] is None and w["preview"]["group_counts"]["conflict"]==1)
        require(not any(v["stage"]=="L07-merged" for v in w["stages"]))
        negative=dict(kind="conflict_withheld",input_sha256=sha(payload),output_sha256=sha(e.stdout),executed_families=ledger(w,s,PINS[s]["families"]))
    if s=="C":
        q=parse(raw);q["known_at"]="2026-01-01T00:00:00Z";payload=canon(q)
        e=_run(root,s,payload)
        require(e.returncode==2 and not e.stdout and parse(e.stderr)["error"]=="SELECTION_GATE","C cutoff refusal mismatch")
        q=parse(raw);q["chains"][0]["anchor"]["entry_sha256"]="f"*64;payload2=canon(q)
        e2=_run(root,s,payload2)
        require(e2.returncode==2 and not e2.stdout and parse(e2.stderr)["error"]=="CHAIN_GATE","C chain refusal mismatch")
        negative=dict(kind="cutoff_and_chain_refused",input_sha256=sha(payload),stderr_sha256=sha(e.stderr),
                      second_input_sha256=sha(payload2),second_stderr_sha256=sha(e2.stderr),emitted_family_ledger=None,credited_families=[])
    if s=="D":
        require(result["alignment_status"]=="separate_domains" and result["exact_point_grid_receipt"] is None)
        payload=(folder/"example.aligned.json").read_bytes();e=_run(root,s,payload)
        require(e.returncode==0 and not e.stderr and e.stdout==(folder/"example.aligned.expected.json").read_bytes(),"D aligned fixture mismatch")
        aligned=parse(e.stdout);af=_positive_checks(s,aligned)
        require(aligned["alignment_status"]=="explicit_degenerate_point_tags" and aligned["exact_point_grid_receipt"] is not None)
        additional_positive.append(dict(kind="explicit_aligned",input_sha256=sha(payload),output_sha256=sha(e.stdout),executed_families=af))
    if s=="E":
        payload=(folder/"example.withheld.json").read_bytes();e=_run(root,s,payload)
        require(e.returncode==0 and not e.stderr and e.stdout==(folder/"example.withheld.expected.json").read_bytes(),"E withheld fixture mismatch")
        w=parse(e.stdout);require(w["status"]=="threshold_infeasible" and w["partition_preview"] is None and w["hypothetical_eligible_rate_compatibility"] is None and w["receipts"]["partition_sha256"] is None)
        negative=dict(kind="threshold_withheld",input_sha256=sha(payload),output_sha256=sha(e.stdout),executed_families=ledger(w,s,["L10","L12"]))
    return dict(slice=s,executed_families=fam,positive_input_sha256=sha(raw),positive_output_sha256=sha(expected),additional_positive=additional_positive,negative=negative)

def _accept_fixed(slices,originals):
    packs=[(s,archive_files(originals/("slice-"+s+".zip"),PINS[s])) for s in slices]
    joined,collisions,segregated=join_members(packs)
    independent=[];same_tree=[]
    with tempfile.TemporaryDirectory() as tmp:
        workspace=Path(tmp)
        for s,files in packs:
            p=workspace/("separate-"+s);p.mkdir();install(p,files)
            expected=fingerprint(files);require(snapshot(p)==expected)
            result=run_slice(p,s);require(snapshot(p)==expected)
            independent.append(result)
        p=workspace/"joined";p.mkdir();install(p,joined)
        expected=fingerprint(joined);require(snapshot(p)==expected)
        evidence=workspace/"segregated-root-checksums";evidence.mkdir()
        for s,b in segregated.items():(evidence/("slice-"+s+".SHA256SUMS")).write_bytes(b)
        for s in slices:
            require(snapshot(p)==expected)
            result=run_slice(p,s);require(snapshot(p)==expected)
            same_tree.append(result)
    require(independent==same_tree,"separate vs joined results differ")
    families=[f for x in same_tree for f in x["executed_families"]]
    require(len(families)==len(set(families)),"family overlap cannot receive separate credit")
    fixtures=sum(1+len(x["additional_positive"])+(x["negative"].get("kind")=="threshold_withheld") for x in same_tree)
    supplemental=sum(2 if x["negative"].get("kind")=="cutoff_and_chain_refused" else 1 if x["negative"].get("kind") in ("strict_refusal","conflict_withheld") else 0 for x in same_tree)
    return dict(schema="pocket.lattice.l20.joined_v3_acceptance.v1",slices=list(slices),
                source_archives={s:dict(PINS[s],path=PREFIX+PINS[s]["folder"]+"Pocket-Lattice-L20-V3-"+s+"-compositional-source.zip") for s in slices},
                exact_published_fixture_matches_per_tree=fixtures,supplemental_gate_controls_per_tree=supplemental,
                literal_cli_invocations_total=2*(fixtures+supplemental),
                distinct_executed_families=sorted(set(families)),
                distinct_executed_count=len(set(families)),portfolio_total=19,unexecuted_families=sorted(ALL_FAMILIES-set(families)),
                source_tree_files=len(joined),source_tree_fingerprint_sha256=sha(canon(fingerprint(joined))),source_tree_fingerprint=fingerprint(joined),same_byte_path_collisions=collisions,
                segregated_root_manifests={s:dict(bytes=len(b),sha256=sha(b)) for s,b in sorted(segregated.items())},
                separate_original_results=independent,joined_same_tree_results=same_tree,source_tree_unchanged_after_each_call=True,
                scope="five distinct linked synthetic workflows in same exact admitted clean source tree only; not one end-to-end workflow; L13 is original dictionary renderer, D L18 import only, E threshold withheld L10/L12 only",
                main_or_installed_host_verified=False,native_or_deployment_verified=False)

def main():
    try:
        require(tuple(PINS)==EXPECTED_ORDER,"not all five reviewed slice pins frozen")
        r=_accept_fixed(EXPECTED_ORDER,HERE/"originals")
        require(r["distinct_executed_count"]==19,"not all 19 actually invoked")
        print(canon(r).decode("ascii"))
    except (ValueError,OSError,RuntimeError,KeyError,TypeError,zipfile.BadZipFile,subprocess.TimeoutExpired) as exc:
        print("JOINED_ACCEPTANCE_REFUSED: "+str(exc),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
