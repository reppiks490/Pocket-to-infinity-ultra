"""Build and verify a complete, credential-free ZIP from a reviewed Git commit.

The baseline, fixture and optional CPU data are byte-pinned inputs.
Never upload a private baseline to a public branch. No network or installation.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]
START = "3652fd98edb335aa34cb1855177112e87688ba61"
CLAIM = "4cb101d1588960bd5863b57b2601b8dde6ad1f8a"
BRANCH = "model/orbit/T-318"
W08_SOURCE = "13ed51cf65c1de8aa81c3715a2666dd9a6d2d33b2b087f67710c8ae74f9f58ff"
W08_PORTABLE = "29773b9d9cbec7ec42325de763709a3693409d14d01c714ee460f609e6d85027"
OMIT = {"ACCESS.md","KEYS.md","snapshot/STORAGE-LINKS.md"}
IGNORED = {"secrets","orbit_delivery",".git","__pycache__","node_modules"}
RISK = re.compile(rb"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{32,}|"
                  rb"sk-[A-Za-z0-9_-]{32,}|-----BEGIN [ A-Z]*PRIVATE KEY-----|"
                  rb"https://[^/\s@]+:[^/\s@]+@|[?&](?:token|X-Amz-Signature|sig|auth)=[a-zA-Z0-9-]{15,}|"
                  rb"https?://(?:www\.)?(?:filebin\.net/|dropbox\.com/s/)",re.I)


def check(ok,message):
    if not ok:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args]).decode().strip()


def file_hash(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf8")


def safe_name(path):
    name=PurePosixPath(path)
    check(path and str(name)==path and not name.is_absolute() and ".." not in name.parts and
          not re.search(r"[\\:\x00-\x1f]",path),"Unsafe archive path")
    return name


def excluded(name):
    return (str(name) in OMIT or IGNORED.intersection(name.parts) or name.name.startswith(".env")
            or name.name.endswith((".key",".gpg",".pem",".env",".pyc",".p12",".sqlite",".sqlite3",".db")))


def source_at(commit,dst):
    """Compare exported bytes to Git blob identities, without checking out another branch."""
    table={}
    for line in git("ls-tree","-r","--full-tree","-z",commit).strip("\0").split("\0"):
        info,rel=line.split("\t",1)
        mode,kind,sha=info.split()
        name=safe_name(rel)
        if excluded(name):
            continue
        check(kind=="blob" and mode in ("100644","100755"),"Unexpected non-file in source")
        table[rel]=(mode,sha)
    check(len(set(k.casefold() for k in table))==len(table),"Case-colliding source names")
    raw=subprocess.check_output(["git","-C",str(ROOT),"archive","--format=tar",commit,
                                 "--",".",":(exclude)orbit_delivery"])
    records=[]
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as tf:
        for item in tf:
            if item.isdir():
                continue
            path=safe_name(item.name)
            if excluded(path):
                continue
            check(item.isfile() and item.name in table,"Unexpected archive member")
            mode,oid=table.pop(item.name)
            content=tf.extractfile(item).read()
            check(not RISK.search(content),"Possible private material, inspect "+item.name)
            prefix=("blob "+str(len(content))+"\0").encode()
            algorithm="sha1" if len(oid)==40 else "sha256"
            check(hashlib.new(algorithm,prefix+content).hexdigest()==oid,"Export differs from Git")
            target=dst/path
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(content)
            if mode=="100755":
                target.chmod(0o755)
            records.append(dict(path=item.name,mode=mode,blob=oid,bytes=len(content),
                                sha256=hashlib.sha256(content).hexdigest()))
    check(not table,"Incomplete source export")
    for name in OMIT:
        file=dst/name
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_text("# Omitted from distribution\n\nPrivate transfer and account data stay outside this handoff.\n")
    return sorted(records,key=lambda r:r["path"])


def command(path,*args):
    with tempfile.TemporaryDirectory(prefix="orbit-check-",dir=path.parent) as tmp:
        env={"HOME":tmp,"TMPDIR":tmp,"LANG":"C.UTF-8","TZ":"UTC","PATH":os.environ["PATH"]}
        return subprocess.check_output([sys.executable,"-IBS",*args],cwd=path,env=env,timeout=90)


def inventory(root,src,portable):
    location=root/"route-inventories"
    location.mkdir()
    def capture(label,*args):
        value=json.loads(command(src,*args))
        save(location/(label+".json"),value)
        return value
    counts=capture("orbit-counts","pocket.py","pilot","counts")
    entries=capture("orbit-catalog","pocket.py","pilot","catalog")
    native=capture("native","portable_unified/unified.py","list")
    network=capture("network","portable_public_metadata/native_public_metadata.py","list")
    names={r["route"] for r in entries}
    check(len(names)==len(entries)==counts["ids"],"Invalid inventory")
    check(not names.intersection(row["name"] for row in network),"Connector collision")
    lab=json.loads((src/"orbit/lab/manifest.json").read_text())
    check(len(lab)==counts["on_device"] and all(t["name"] in names for t in lab),"Device inventory drift")
    result=dict(orbit_ids=len(entries),includes_study=1,workflows=counts["workflows"],
                device_subset=len(lab),native_worker_inventory=len(native),
                separate_network_operations=len(network),engine_counts=counts["by_engine"],
                note="Inventories overlap. Never add native workers, workflows or device IDs to Orbit totals.")
    if portable:
        with ZipFile(portable) as archive:
            w08=json.loads(archive.read("ROUTE-INVENTORY.json"))["routes"]
        local={x["route"] for x in w08 if x["kind"]=="local_compute"}
        public={x["route"] for x in w08 if x["kind"]=="public_read"}
        check(len(local)==1093 and len(public)==293 and not names.intersection(public),"W08 mismatch")
        result.update(w08_exact_overlaps=sorted(local&names),w08_new_ids=len(local-names),
                      w08_public_excluded=len(public),combined_ids=len(local|names))
    save(root/"ROUTE-RECONCILIATION.json",result)
    return result


def archive(root,dst,when):
    with ZipFile(dst,"x",allowZip64=True) as out:
        for p in sorted(root.rglob("*")):
            if p.is_dir():
                continue
            check(p.is_file() and not p.is_symlink(),"Bad source member")
            name="Pocket/"+p.relative_to(root).as_posix()
            info=ZipInfo(name,when)
            info.create_system=3
            info.external_attr=(stat.S_IFREG|(0o755 if p.stat().st_mode&0o111 else 0o644))<<16
            info.compress_type=ZIP_STORED if p.suffix in (".zip",".safetensors") else ZIP_DEFLATED
            with out.open(info,"w") as w,p.open("rb") as f:
                shutil.copyfileobj(f,w,1024*1024)


def replay(file,target,original,counts,model=None):
    with ZipFile(file) as z:
        check(z.testzip() is None,"ZIP CRC mismatch")
        names=z.namelist()
        check(len(names)==len(set(k.casefold() for k in names)),"Duplicate members")
        for name in names:
            check(safe_name(name).parts[0]=="Pocket","Unexpected archive root")
        z.extractall(target)
    extracted=target/"Pocket"
    def hashes(base):
        return {p.relative_to(base).as_posix():file_hash(p) for p in base.rglob("*") if p.is_file()}
    check(hashes(extracted)==hashes(original),"Extracted files differ from source")
    src=extracted/"ULTRA/source"
    check(json.loads(command(src,"pocket.py","pilot","counts"))["ids"]==counts["orbit_ids"],"Count drift")
    command(src,"scripts/freeze_labs.py","--check")
    check(command(src,"pocket.py","pilot","atlas")==(extracted/"Pocket-Atlas.html").read_bytes(),
          "Atlas export drift")
    comparison=extracted/"Pocket-Trials.html"
    if comparison.exists():
        check(command(src,"scripts/orbit_benchmark_report.py")==comparison.read_bytes(),
              "CPU report changed on extraction")
    payload=json.loads((src/"examples/orbit-process-review.json").read_bytes())
    raw=json.dumps(payload,separators=(",",":"))
    plan=json.loads(command(src,"pocket.py","pilot","plan",raw))
    run=json.loads(command(src,"pocket.py","pilot","run",raw,"--approve",plan["plan_sha256"]))
    check(run["status"]=="EXECUTED" and run["result"]["repair"]["total_cost"]==2,"Replay mismatch")
    if "combined_ids" in counts:
        w08=extracted/"W08/Pocket-W08-portable.zip"
        check(file_hash(w08)==W08_PORTABLE,"Portable bundle changed")
        check(file_hash(extracted/"W08/Pocket-W08-complete-source.zip")==W08_SOURCE,"W08 source changed")
        actual=json.loads(command(src,"tests/check_orbit_portable.py",str(w08)))
        check(actual["inventory"]["ids"]==counts["combined_ids"],"W08 integration mismatch")
    if model:
        info=json.loads(command(src,"scripts/fetch_cpu_data.py",str(extracted/"Optional/model")))
        check(model==info and info["tensor_count"]==272,"Model verification drift")
    return {"clean_extraction":True,"crc":True,"all_files_identical":True,"atlas_regenerated":True,
            "model_data_verified":bool(model),
            "comparison_regenerated":comparison.exists(),
            "members":len(names),"replayed_process_result_sha256":run["result_sha256"]}


def include_model(directory,root,src):
    """Quarantined numeric data, exact file list, never from an arbitrary folder walk."""
    report=json.loads(command(src,"scripts/fetch_cpu_data.py",str(directory)))
    files=report["files"]
    check(set(files)=={"config.json","tokenizer.json","tokenizer_config.json","model.safetensors"}
          and report["license"]=="Apache-2.0" and report["bytes"]==271169733,"Model manifest mismatch")
    dest=root/"Optional/model"
    dest.mkdir(parents=True)
    for name,data in files.items():
        path=directory/name
        check(path.is_file() and not path.is_symlink(),"Unexpected model input")
        shutil.copyfile(path,dest/name)
        check(file_hash(dest/name)==data["sha256"],"Input changed during copy")
    for file in ["LICENSE-Apache-2.0.txt","README.md"]:
        shutil.copyfile(src/"orbit_cpu"/file,dest.parent/file)
    save(dest.parent/"DATA-MANIFEST.json",report)
    return report


def build(out,revision,main,source,portable,model_data=None):
    check(not out.resolve().is_relative_to(ROOT),"Use an output directory outside this repository.")
    out.mkdir(exist_ok=True,parents=True)
    head=git("rev-parse","--verify",revision+"^{commit}")
    git("merge-base","--is-ancestor",CLAIM,head)
    base=git("merge-base",head,main)
    check(bool(portable)==bool(source),"Supply both W08 packages or neither")
    check(not model_data or source,"Quarantined data belong only in the private full distribution")
    kind="Full" if source else "Source"
    filename="Pocket-"+kind+"-T318-"+head[:12]+".zip"
    check(not any((out/(filename+s)).exists() for s in ("",".sha256",".verified.json")),"Keep existing checkpoint")
    stamp=datetime.datetime.fromtimestamp(int(git("show","-s","--format=%ct",head)),datetime.timezone.utc)
    when=stamp.timetuple()[:6]
    with tempfile.TemporaryDirectory(prefix=".orbit-stage-",dir=out) as d:
        work=Path(d)
        root=work/"Pocket"
        src=root/"ULTRA/source"
        src.mkdir(parents=True)
        rows=source_at(head,src)
        save(root/"SOURCE-MANIFEST.json",rows)
        if source:
            files=[(source,W08_SOURCE,"Pocket-W08-complete-source.zip"),(portable,W08_PORTABLE,"Pocket-W08-portable.zip")]
            (root/"W08").mkdir()
            for path,pin,label in files:
                check(path.is_file() and not path.is_symlink() and file_hash(path)==pin,"Wrong pinned baseline input")
                with ZipFile(path) as z:
                    check(z.testzip() is None,"Baseline ZIP damaged")
                shutil.copyfile(path,root/"W08"/label)
        model=include_model(model_data,root,src) if model_data else None
        counts=inventory(root,src,portable)
        (root/"Pocket-Atlas.html").write_bytes(command(src,"pocket.py","pilot","atlas"))
        if (src/"scripts/orbit_benchmark_report.py").exists():
            (root/"Pocket-Trials.html").write_bytes(command(src,"scripts/orbit_benchmark_report.py"))
        meta=dict(branch=BRANCH,start=START,claim=CLAIM,integrated_main=base,head=head,
                  tree=git("rev-parse",head+"^{tree}"),parents=git("show","-s","--format=%P",head).split(),
                  source_files=len(rows),model_revision=model["revision"] if model else None,
                  w08_source_sha256=W08_SOURCE if source else None,
                  w08_portable_sha256=W08_PORTABLE if source else None)
        save(root/"BASELINE.json",meta)
        for label,ref in [("MAIN",base),("START",START)]:
            changes=git("diff","--name-status","--no-renames",ref,head)
            (root/("CHANGED-FILES-SINCE-"+label+".txt")).write_text(changes+"\n")
        history=git("log","--format=%H %P %s","--topo-order",START+".."+head)
        check(not RISK.search(history.encode()),"Private URL detected in history")
        (root/"COMMITS.txt").write_text(history+"\n")
        shutil.copyfile(src/"reports/ORBIT-RUNTIME.md",root/"DEPENDENCIES-AND-LICENSES.md")
        note=("Includes the complete W08 source and the exact portable runtime in `W08/`. "
              "This checkpoint has "+str(counts["combined_ids"])+" combined registered IDs including one study."
              if source else "Includes this branch’s complete source. The separate historical W08 input is optional and excluded from this distribution.")
        note+=("\n\nOptional unmodified SmolLM2 data, license and provenance are in `Optional/`. "
               "Keep them outside the source and Git. They are never loaded by default."
               if model else "\n\nOptional model data are excluded. The checked guide works independently.")
        (root/"HANDOFF.md").write_text(f"""# Pocket to Infinity · Orbit T-318

Source commit `{head}` on `{BRANCH}`, tree `{meta['tree']}`.
Start `{START}`, claim `{CLAIM}`, integrated main `{base}`.
Full parents, history and file-level changes are in `BASELINE.json`,
`COMMITS.txt` and both `CHANGED-FILES-SINCE-*.txt` lists.

{note}

## What runs

Open `Pocket-Atlas.html` offline or work from `ULTRA/source/`.
{("Explore the recorded benchmark and all completions in `Pocket-Trials.html`." if (root/"Pocket-Trials.html").exists() else "")}
This revision has {counts['orbit_ids']} registered Orbit IDs including one study,
{counts['device_subset']} of these support direct on-device execution, and
{counts['workflows']} reusable workflows. Inspect `ROUTE-RECONCILIATION.json`.
The source handoff below describes the completed work and remaining tasks.
Receipts are in `ULTRA/source/reports/receipts/`. Run the commands in
`DEPENDENCIES-AND-LICENSES.md`. Per-file Git blob IDs and SHA-256 are in
`SOURCE-MANIFEST.json`. Check `SHA256SUMS` from the extracted Pocket folder.

## Merge

Pepe can fetch `git fetch origin {BRANCH}`, compare `git rev-parse FETCH_HEAD`
with the source commit above and check out that exact source in a fresh worktree.
Inspect the diff against your current main. Preserve concurrent work, run the
tests and merge the verified revision only after review. Do not overlay extracted
files onto an existing checkout. No installation, activation, account change,
live site change or release is included.

Transfer links, account guidance, secrets, databases, local state, Git internals
and previous delivery ZIPs are excluded. ACCESS.md, KEYS.md and
snapshot/STORAGE-LINKS.md are replaced with explanatory notes.

---

"""+(src/"HANDOFF.md").read_text().split("## Prior checkpoint",1)[0])
        checks="".join(f"{file_hash(p)}  {p.relative_to(root).as_posix()}\n" for p in sorted(root.rglob("*")) if p.is_file())
        (root/"SHA256SUMS").write_text(checks)
        dst=work/filename
        archive(root,dst,when)
        proof=replay(dst,work/"extract",root,counts,model)
        result=dict(meta,**proof,filename=filename,bytes=dst.stat().st_size,sha256=file_hash(dst),inventory=counts)
        save(work/(filename+".verified.json"),result)
        (work/(filename+".sha256")).write_text(f"{result['sha256']}  {filename}\n")
        for suffix in ("",".sha256",".verified.json"):
            os.link(work/(filename+suffix),out/(filename+suffix))
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--revision",default="HEAD")
    parser.add_argument("--main",default="origin/main")
    parser.add_argument("--w08-source",type=Path)
    parser.add_argument("--w08-portable",type=Path)
    parser.add_argument("--model-data",type=Path,help="Private full archives only. Verified optional CPU data.")
    args=parser.parse_args()
    build(args.output.resolve(),args.revision,args.main,args.w08_source,args.w08_portable,args.model_data)
