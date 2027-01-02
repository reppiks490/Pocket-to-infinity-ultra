"""Read-only acceptance preflight for reviewed Pocket v4 overlay ZIP receipts.

No extraction, imports from archive, native execution, or permission grant.
The expected whole digest must come from a separately trusted source.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path,PurePosixPath
import re
import stat
import zipfile

MAX_ARCHIVE=4*1024*1024
MAX_FILE=2*1024*1024
MAX_TOTAL=16*1024*1024
MAX_ENTRIES=256
SHA256=re.compile(r"[0-9a-f]{64}\Z")
GIT=re.compile(r"[0-9a-f]{40}\Z")

class AcceptanceRefusal(ValueError): pass

def require(ok,reason):
    if not ok:raise AcceptanceRefusal(reason)
def matches(pattern,x):return type(x) is str and pattern.fullmatch(x) is not None
def sha(data):return hashlib.sha256(data).hexdigest()
def git_blob(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def safe(path):
    require(type(path) is str and 0<len(path)<=256 and all(32<=ord(c)<127 for c in path) and "\\" not in path,
            "unsafe package path")
    p=PurePosixPath(path)
    require(not p.is_absolute() and str(p)==path and path!="." and ".." not in p.parts and len(p.parts)<=24,
            "unsafe package path")
    return path

def unique(pairs):
    r={}
    for k,v in pairs:
        require(k not in r,"duplicate specification key")
        r[k]=v
    return r

def path_list(values):
    require(type(values) is list and len(values)<=MAX_ENTRIES,"bounded path list required")
    paths=[safe(x) for x in values]
    require(len(set(paths))==len(paths),"duplicate specification path")
    return paths

def verify_package(data,expected_sha256):
    require(type(data) is bytes and 0<len(data)<=MAX_ARCHIVE and matches(SHA256,expected_sha256) and sha(data)==expected_sha256,
            "archive digest or size mismatch")
    files={}
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            entries=z.infolist()
            require(0<len(entries)<=MAX_ENTRIES and sum(x.file_size for x in entries)<=MAX_TOTAL,"archive entry/size budget exceeded")
            for info in entries:
                name=safe(info.filename)
                kind=stat.S_IFMT(info.external_attr>>16)
                require(name not in files and not info.is_dir() and kind in (0,stat.S_IFREG)
                        and not (info.flag_bits&1) and info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
                        and 0<=info.file_size<=MAX_FILE,"unsupported or duplicate archive entry")
                with z.open(info) as stream:payload=stream.read(MAX_FILE+1)
                require(len(payload)==info.file_size,"archive entry byte count mismatch")
                files[name]=payload
        require({"README.md","SPEC.json","assemble.py","SHA256SUMS"}<=files.keys(),"required package metadata missing")
        declared={}
        for line in files["SHA256SUMS"].decode("utf-8").splitlines():
            parts=line.split("  ",1)
            require(len(parts)==2 and matches(SHA256,parts[0]),"invalid manifest checksum")
            digest,name=parts[0],safe(parts[1])
            require(name not in declared,"duplicate manifest path")
            declared[name]=digest
        require(set(declared)==files.keys()-{"SHA256SUMS"},"manifest inventory mismatch")
        require(all(sha(files[p])==digest for p,digest in declared.items()),"manifest byte hash mismatch")
        spec=json.loads(files["SPEC.json"].decode("utf-8"),object_pairs_hook=unique)
        require(type(spec) is dict and spec.get("schema")=="pocket.integration.overlay/1" and matches(GIT,spec.get("base_commit")),
                "unknown specification schema or base commit")
        base=spec.get("base_files")
        require(type(base) is list and 0<len(base)<=MAX_ENTRIES,"base file pins missing")
        base_paths=[]
        for item in base:
            require(type(item) is dict and set(item)=={"path","git_blob"} and matches(GIT,item["git_blob"]),
                    "invalid base file pin")
            base_paths.append(safe(item["path"]))
        require(len(set(base_paths))==len(base_paths),"duplicate base pin")
        overlays=path_list(spec.get("overlay_paths"))
        evidence=path_list(spec.get("evidence_paths",[]))
        require(bool(overlays) and all(p.startswith("evidence/") for p in evidence),"invalid overlay/evidence paths")
        expected={"README.md","SPEC.json","assemble.py","SHA256SUMS",*evidence,*("overlay/"+p for p in overlays)}
        require(expected==set(files),"spec inventory mismatch")
        pins=spec.get("overlay_git_blobs")
        if "overlay_git_blobs" not in spec:
            status,verified="REVIEW_REQUIRED_LEGACY_PINS",0
        else:
            require(type(pins) is dict and set(pins)==set(overlays),"overlay pin closure missing")
            require(all(matches(GIT,pins[p]) and git_blob(files["overlay/"+p])==pins[p] for p in overlays),
                    "overlay source pin mismatch")
            status,verified="PIN_CLOSURE_VERIFIED",len(overlays)
        return {"status":status,"archive_sha256":expected_sha256,"entries":len(files),
                "manifest_checksums_verified":len(declared),"base_pins_declared":len(base_paths),
                "base_bytes_verified":False,"overlay_pins_verified":verified,"evidence_files":len(evidence),
                "scope":"archive_internal_pin_closure_only","execution_authorized":False,
                "source_authenticity_verified":False}
    except AcceptanceRefusal:raise
    except (OSError,zipfile.BadZipFile,RuntimeError,ValueError,TypeError,KeyError,OverflowError,RecursionError):
        raise AcceptanceRefusal("malformed or unavailable package") from None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path);p.add_argument("sha256")
    a=p.parse_args()
    try:
        require(a.archive.is_file() and not a.archive.is_symlink() and a.archive.stat().st_size<=MAX_ARCHIVE,"bounded ordinary package required")
        with a.archive.open("rb") as f:data=f.read(MAX_ARCHIVE+1)
        result=verify_package(data,a.sha256)
    except (OSError,AcceptanceRefusal) as e:
        print(json.dumps({"status":"REFUSED","reason":str(e) if isinstance(e,AcceptanceRefusal) else "package unavailable","execution_authorized":False}))
        return 4
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"]=="PIN_CLOSURE_VERIFIED" else 3

if __name__=="__main__":raise SystemExit(main())
