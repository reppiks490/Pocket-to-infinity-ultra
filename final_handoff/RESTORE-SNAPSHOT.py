"""Restore the final review capsule without executing archived source."""
import argparse,hashlib,json,stat,zipfile,os,re
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,msg):
    if not x:raise ValueError(msg)
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'duplicate key');out[k]=v
    return out
p=argparse.ArgumentParser();p.add_argument("capsule",type=Path);p.add_argument("destination",type=Path);p.add_argument("--sha256",required=True);a=p.parse_args()
require(re.fullmatch(r"[0-9a-f]{64}",a.sha256) is not None,"exact capsule SHA required")
require(a.capsule.is_file() and a.capsule.stat().st_size<=128*1024*1024,"bounded capsule")
require(sha(a.capsule.read_bytes())==a.sha256,"capsule hash mismatch")
require(not os.path.lexists(a.destination),"destination already exists")
with zipfile.ZipFile(a.capsule) as z:
    infos=z.infolist();names=[i.filename for i in infos];require(len(names)==len(set(names)) and len(names)<=25000,"ZIP entry closure")
    require(sum(i.file_size for i in infos)<=256*1024*1024,"capacity")
    for i in infos:require(not i.is_dir() and not i.flag_bits&1 and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),"ordinary ZIP member required")
    manifest=json.loads(z.read("ARCHIVE-MANIFEST.json"),object_pairs_hook=unique)
    files=manifest["files"];require(len(files)==manifest["file_count"],"file count mismatch")
    expected={"ARCHIVE-MANIFEST.json","HANDOFF.md","RESTORE-SNAPSHOT.py"}|{"objects/"+v["sha256"] for v in files.values()}
    require(expected==set(names),"object closure mismatch")
    objects={};folded=set();dirs={}
    for name,v in files.items():
        parts=name.split("/");require(len(name)<=1024 and all(part not in ("",".","..") and re.fullmatch(r"[A-Za-z0-9._ -]+",part) for part in parts),"unsafe path")
        f=name.casefold();require(f not in folded,"case collision");folded.add(f)
        for n in range(1,len(parts)):
            prefix="/".join(parts[:n]);require(dirs.setdefault(prefix.casefold(),prefix)==prefix,"directory case collision")
        h=v["sha256"];require(re.fullmatch(r"[0-9a-f]{64}",h) is not None,"invalid hash")
        if h not in objects:
            b=z.read("objects/"+h);require(sha(b)==h,"object digest mismatch");objects[h]=b
        require(len(objects[h])==v["bytes"],"size mismatch")
    require(not folded.intersection(dirs),"file/directory collision")
    require(sum(v["bytes"] for v in files.values())<=256*1024*1024,"restored size cap")
    import tempfile,shutil,ctypes
    dest=a.destination.absolute();parent=dest.parent.resolve(strict=True)
    require(parent==dest.parent,"aliased destination")
    stage=Path(tempfile.mkdtemp(prefix=".pocket-review-",dir=parent))
    try:
        for name,v in files.items():
            out=stage/name;out.parent.mkdir(parents=True,exist_ok=True)
            with out.open("xb")as f:f.write(objects[v["sha256"]])
        for name,v in files.items():require(sha((stage/name).read_bytes())==v["sha256"],"restored digest mismatch")
        fn=ctypes.CDLL(None,use_errno=True).renameat2
        fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
        require(fn(-100,os.fsencode(stage),-100,os.fsencode(dest),1)==0,"publish failed/no overwrite")
        print(json.dumps({"status":"VERIFIED_RESTORED","files":len(files),"bytes":sum(v["bytes"] for v in files.values()),"execution_authorized":False}))
    finally:
        if stage.exists():shutil.rmtree(stage)
