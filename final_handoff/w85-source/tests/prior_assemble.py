#!/usr/bin/env python3
"""Assemble this review overlay onto an explicit exact base COPY, no execution."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys

HERE=Path(__file__).resolve().parent
MAX_FILE=2*1024*1024

def safe_path(text):
    p=PurePosixPath(text)
    if not text or p.is_absolute() or ".." in p.parts or str(p)!=text or "\\" in text:
        raise ValueError("unsafe manifest path")
    return Path(*p.parts)

def read(root,rel):
    p=root/safe_path(rel)
    if p.resolve(strict=True)!=p or not stat.S_ISREG(p.lstat().st_mode):
        raise ValueError("nonregular or linked input")
    if p.stat().st_size>MAX_FILE:
        raise ValueError("input exceeds fixed bound")
    data=p.read_bytes()
    if len(data)>MAX_FILE:
        raise ValueError("input exceeds fixed bound")
    return data

def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def assemble(base,dest):
    base=base.absolute()
    if base.resolve(strict=True)!=base:raise ValueError("base must be an ordinary directory")
    if dest.exists() or dest.is_symlink():raise ValueError("destination already exists")
    dest=dest.parent.resolve(strict=True)/dest.name
    expected={}
    for line in read(HERE,"SHA256SUMS").decode("utf-8").splitlines():
        sha,path=line.split("  ",1)
        if path in expected or len(sha)!=64:raise ValueError("invalid package checksum table")
        data=read(HERE,path)
        if hashlib.sha256(data).hexdigest()!=sha:raise ValueError("package hash mismatch")
        expected[path]=data
    spec=json.loads(expected["SPEC.json"])
    if spec["schema"]!="pocket.integration.overlay/1":raise ValueError("unexpected package schema")
    files={}
    for item in spec["base_files"]:
        rel=item["path"]
        if rel in files:raise ValueError("duplicate base path")
        data=read(base,rel)
        if git_blob(data)!=item["git_blob"]:raise ValueError("base source pin mismatch: "+rel)
        files[rel]=data
    for rel in spec["overlay_paths"]:
        files[rel]=expected["overlay/"+rel]
    dest.mkdir(mode=0o700)
    try:
        for rel,data in sorted(files.items()):
            p=dest/safe_path(rel)
            p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with p.open("xb") as f:f.write(data)
        if any(read(dest,rel)!=data for rel,data in files.items()):
            raise ValueError("assembled bytes mismatch")
    except BaseException:
        shutil.rmtree(dest)
        raise
    return {"status":"ASSEMBLED_REVIEW_ONLY","files":len(files),
            "base":spec["base_commit"],"execution_authorized":False}

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base",type=Path,required=True)
    ap.add_argument("--dest",type=Path,required=True)
    args=ap.parse_args()
    try:print(json.dumps(assemble(args.base,args.dest),sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(json.dumps({"status":"REFUSED","reason":str(e)}),file=sys.stderr)
        sys.exit(2)
