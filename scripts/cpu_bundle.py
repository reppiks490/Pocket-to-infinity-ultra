"""Reassemble the optional, public Apache-2.0 numeric files without network access.

The ordinary Pocket implementation and underlying model publication stand
independently. This program will never activate, execute or install a model.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from zipfile import ZipFile,ZipInfo,ZIP_STORED

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit_cpu.assets import PINS,REPO,REVISION,checked_path,inspect,read,require

NAME="Pocket-CPU-"+REVISION[:12]+".zip"
CHUNK=30*1024*1024
LICENSE=ROOT/"orbit_cpu/LICENSE-Apache-2.0.txt"
LICENSE_PIN="cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
ATTRIBUTION=f"""Optional data for the Pocket CPU host
=====================================

Hugging Face, {REPO}
https://huggingface.co/{REPO}/tree/{REVISION}

The four unmodified data files in model/ are distributed under the
Apache License, Version 2.0. See LICENSE-Apache-2.0.txt for the terms.
This copy contains no downloaded programs, model loaders or installers.
There is no endorsement by the upstream authors.

Keep this folder outside the Pocket source tree. On a machine with Pocket,
pass the absolute path to model/ to scripts/fetch_cpu_data.py to verify
the files. Loading is optional, local and explicit.
""".encode("utf8")
# A stable archive identity is checked independently of the downloaded manifest.
DISTRIBUTION="ae9ab5c31c66aeceffd226b68e72608237405f84dacf8a5d51f6289bd5c0e6f8"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def contents():
    require(sha(LICENSE)==LICENSE_PIN,"License file changed.")
    return {"LICENSE-Apache-2.0.txt":LICENSE.read_bytes(),"README.txt":ATTRIBUTION}


def check_archive(path):
    notices=contents()
    expected={"model/"+n:v for n,v in PINS.items()}
    expected.update({k:(len(v),hashlib.sha256(v).hexdigest()) for k,v in notices.items()})
    with ZipFile(path) as z:
        require(len(z.infolist())==len(expected) and set(z.namelist())==expected.keys())
        for item in z.infolist():
            n,pin=expected[item.filename]
            require(not item.flag_bits&1 and item.file_size==n and stat.S_ISREG(item.external_attr>>16))
            h=hashlib.sha256()
            with z.open(item) as f:
                while block:=f.read(1024*1024):
                    h.update(block)
            require(h.hexdigest()==pin,"Archive data do not match the published input pins.")


def write_record(directory,record):
    with (directory/"MANIFEST.json").open("x",encoding="utf8") as out:
        out.write(json.dumps(record,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    with (directory/"SHA256SUMS").open("x",encoding="utf8") as out:
        for item in record["parts"]:
            out.write(f"{item['sha256']}  {item['name']}\n")
    with (directory/(NAME+".sha256")).open("x",encoding="utf8") as out:
        out.write(f"{record['sha256']}  {NAME}\n")
    for name,raw in contents().items():
        with (directory/name).open("xb") as out:
            out.write(raw)


def create(folder,output):
    """Create an independently rebuildable, read-only distribution outside Git."""
    info=inspect(folder)
    checked_path(output)
    require(not output.exists(),"New output directory required.")
    output.mkdir(parents=True,mode=0o700)
    target=output/NAME
    notices=contents()
    with ZipFile(target,"x",compression=ZIP_STORED) as z:
        for name in sorted(list(notices)+["model/"+n for n in PINS]):
            member=ZipInfo(name,(2026,12,30,0,0,0))
            member.create_system=3
            member.external_attr=(stat.S_IFREG|0o644)<<16
            with z.open(member,"w") as stream:
                # Streaming avoids a second large memory allocation. Store
                # raw files so rebuilding the exact bytes is zlib-independent.
                if name in notices:
                    stream.write(notices[name])
                else:
                    data=read(folder,name[6:])
                    stream.write(data)
                    del data
    check_archive(target)
    bundle=sha(target)
    require(bundle==DISTRIBUTION,"Unexpected distribution SHA-256.")
    parts=output/"parts"
    parts.mkdir()
    table=[]
    with target.open("rb") as src:
        while chunk:=src.read(CHUNK):
            path=parts/(NAME+f".part{len(table)+1:03d}")
            with path.open("xb") as writer:
                writer.write(chunk)
            table.append(dict(name=path.name,bytes=len(chunk),sha256=sha(path)))
    record=dict(name=NAME,bytes=target.stat().st_size,sha256=bundle,
                source=info,part_size=CHUNK,parts=table)
    write_record(parts,record)
    return record


def metadata(parts):
    p=parts/"MANIFEST.json"
    require(p.is_file() and not p.is_symlink() and p.stat().st_size<=32768)
    record=json.loads(p.read_bytes())
    require(record["name"]==NAME and type(record["bytes"]) is int and
            record["sha256"]==DISTRIBUTION and isinstance(DISTRIBUTION,str) and
            record["source"]["revision"]==REVISION and record["source"]["model"]==REPO and
            record["source"]["license"]=="Apache-2.0" and record["part_size"]==CHUNK)
    require(271169733<record["bytes"]<=271200000 and len(record["parts"])==(record["bytes"]+CHUNK-1)//CHUNK)
    for i,item in enumerate(record["parts"]):
        require(item["name"]==NAME+f".part{i+1:03d}" and type(item["bytes"]) is int and
                item["bytes"]==min(CHUNK,record["bytes"]-CHUNK*i))
    return record


def join(parts,output,extract=False):
    """Do not trust paths, digests or counts supplied by a parts directory."""
    checked_path(output)
    require(not output.exists(),"Use a new output directory.")
    record=metadata(parts)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=".verifying-") as d:
        stage=Path(d)
        target=stage/NAME
        with target.open("xb") as out:
            for item in record["parts"]:
                path=parts/item["name"]
                require(path.is_file() and not path.is_symlink() and path.stat().st_size==item["bytes"],
                        "Missing or truncated part. Check SHA256SUMS.")
                with path.open("rb") as src:
                    data=src.read(CHUNK+1)
                require(len(data)==item["bytes"] and hashlib.sha256(data).hexdigest()==item["sha256"],
                        "Damaged part. Do not install or run it.")
                out.write(data)
        require(target.stat().st_size==record["bytes"] and sha(target)==DISTRIBUTION,
                "Reassembled data did not match the embedded distribution digest.")
        check_archive(target)
        if extract:
            # All names, types, lengths and hashes are fixed by check_archive.
            with ZipFile(target) as archive:
                archive.extractall(stage)
            result=inspect(stage/"model")
            require(result==record["source"])
        output.mkdir(mode=0o700)
        for p in stage.iterdir():
            p.rename(output/p.name)
    return dict(name=NAME,sha256=DISTRIBUTION,bytes=record["bytes"],parts=len(record["parts"]),
                all_files_verified=True,extracted=extract,network_calls=0)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest="mode",required=True)
    for key in ["join","create"]:
        p=modes.add_parser(key)
        p.add_argument("input",type=Path)
        p.add_argument("output",type=Path)
        if key=="join":
            p.add_argument("--extract",action="store_true")
    a=parser.parse_args()
    out=join(a.input,a.output,a.extract) if a.mode=="join" else create(a.input,a.output)
    print(json.dumps(out,indent=2))
