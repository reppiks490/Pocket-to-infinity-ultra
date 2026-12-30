"""Offline readback for the extracted Astral contribution. Never launches included projects."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
from zipfile import ZipFile

def need(ok,why):
    if not ok:
        raise ValueError(why)

def sha(data):return hashlib.sha256(data).hexdigest()

def safe(name):
    path=PurePosixPath(name)
    need(name and not path.is_absolute() and str(path)==name and '..' not in path.parts and
         not any(c in name for c in '\\:\n\r\0') and not any(part.rstrip(". ")!=part for part in path.parts),
         "Nonportable filename")
    need(path.name.lower() not in (".env","hosting.json","keys.md","access.md",".netrc",".npmrc") and
         not set(path.parts).intersection({".git","secrets","__pycache__","node_modules"}) and
         path.suffix.lower() not in (".pem",".gpg",".p12",".key",".sqlite",".pyc"),"Private or unrelated path")

def hashes(data):
    out={}
    for line in data.decode().splitlines():
        h,sep,k=line.partition('  ')
        need(sep and k and re.fullmatch('[a-f0-9]{64}',h) and k not in out,"Manifest syntax")
        safe(k);out[k]=h
    need(len({name.casefold() for name in out})==len(out),"Case-insensitive collision")
    return out

def verify_zip(file,expected=None):
    if expected:need(sha(file.read_bytes())==expected,"Archive checksum")
    with ZipFile(file) as z:
        names=z.namelist()
        need(len(set(names))==len(names)<=6000 and all(0<=i.file_size<=115000000 and
             (i.external_attr>>16)&0o170000 in (0,0o100000) and not i.flag_bits&1 for i in z.infolist()) and
             sum(i.file_size for i in z.infolist())<=450000000,"Archive metadata")
        manifest=hashes(z.read("SHA256SUMS.txt"))
        need(set(names)==set(manifest)|{"SHA256SUMS.txt"},"Manifest coverage")
        for k,h in manifest.items():need(sha(z.read(k))==h,"Different "+k)
        return len(manifest)

def verify_dir(folder):
    need(not folder.is_symlink() and folder.is_dir(),"Use a physical extraction folder")
    for path in folder.rglob("*"):need(not path.is_symlink(),"Unexpected link")
    manifest=hashes((folder/"SHA256SUMS.txt").read_bytes())
    for k,h in manifest.items():
        p=folder/k
        need(p.is_file() and p.resolve()==folder.resolve()/k and sha(p.read_bytes())==h,"Different "+k)
    extra=[f for f in folder.rglob('*') if f.is_file() and f.relative_to(folder).as_posix() not in manifest
           and f!=folder/'SHA256SUMS.txt']
    need(not extra,"Use a clean extraction without new files")
    refs=json.loads((folder/"REVISIONS.json").read_bytes())
    need(re.fullmatch("[a-f0-9]{40}",refs["head"]),"Missing source revision")
    return len(manifest)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip",type=Path)
    parser.add_argument("--sha256")
    args=parser.parse_args()
    if args.sha256 and not args.zip:parser.error("--sha256 requires --zip")
    files=verify_zip(args.zip,args.sha256) if args.zip else verify_dir(Path(__file__).resolve().parents[1])
    print(json.dumps({"status":"VERIFIED","files":files,"external_calls":0}))
