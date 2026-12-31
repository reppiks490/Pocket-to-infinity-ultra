"""Small generated base/delta tar replay model, not a production archive restorer.

Uncompressed synthetic tar bytes only. Single-writer disposable destination;
no live body, links, opaque archive, deployment or runtime activation.
"""
from contextlib import closing
import hashlib
import io
import os
from pathlib import Path,PurePosixPath
import re
import shutil
import sqlite3
import tarfile
import tempfile

MAX_ARCHIVE_BYTES=8*1024*1024
MAX_FILE_BYTES=1024*1024
MAX_FILES=64
MAX_OPS=128
HASH=re.compile(r"[0-9a-f]{64}\Z")

class RestoreRefusal(ValueError): pass

def require(ok,reason):
    if not ok:raise RestoreRefusal(reason)

def sha(data):return hashlib.sha256(data).hexdigest()
def valid_hash(data):return type(data) is str and HASH.fullmatch(data) is not None

def safe_path(name):
    require(type(name) is str and 0<len(name)<=256 and "\\" not in name and "\x00" not in name,
            "invalid relative fixture path")
    p=PurePosixPath(name)
    require(not p.is_absolute() and str(p)==name and name!="." and ".." not in p.parts and len(p.parts)<=12,
            "invalid relative fixture path")
    require(all(all(32<=ord(c)<127 for c in part) for part in p.parts),"unsupported fixture path characters")
    return name

def _no_prefix_conflict(files):
    keys=set(files)
    for name in keys:
        parts=PurePosixPath(name).parts
        require(not any("/".join(parts[:i]) in keys for i in range(1,len(parts))),"file/directory conflict")
    require(len(keys)<=MAX_FILES,"fixture file limit")
    require(sum(map(len,files.values()))<=MAX_ARCHIVE_BYTES,"fixture byte budget")

def _read_tar(data,digest):
    require(type(data) is bytes and 0<len(data)<=MAX_ARCHIVE_BYTES and valid_hash(digest) and sha(data)==digest,
            "fixture archive digest or bound mismatch")
    files={}
    try:
        with tarfile.open(fileobj=io.BytesIO(data),mode="r:") as t:
            for member in t:
                path=safe_path(member.name)
                require(member.isreg() and path not in files and 0<=member.size<=MAX_FILE_BYTES and len(files)<MAX_FILES,
                        "unsupported or duplicate fixture tar member")
                stream=t.extractfile(member)
                require(stream is not None,"missing fixture bytes")
                with stream:payload=stream.read(MAX_FILE_BYTES+1)
                require(len(payload)==member.size,"fixture member byte count mismatch")
                files[path]=payload
    except (OSError,tarfile.TarError,OverflowError):
        raise RestoreRefusal("invalid fixture tar") from None
    _no_prefix_conflict(files)
    return files

def _digest_inventory(files):return {name:sha(data) for name,data in sorted(files.items())}

def _inventory(value):
    require(type(value) is dict and len(value)<=MAX_FILES,"bounded inventory required")
    for path,digest in value.items():
        safe_path(path); require(valid_hash(digest),"invalid inventory digest")
    return value

def _plan(base,delta,manifest):
    require(type(manifest) is dict and set(manifest)=={"scope","base_sha256","delta_sha256","base_files","operations","final_files","sqlite_paths"}
            and manifest["scope"]=="synthetic_fixture","fixture manifest required")
    expected_base=_inventory(manifest["base_files"])
    expected_final=_inventory(manifest["final_files"])
    original=_read_tar(base,manifest["base_sha256"])
    payload=_read_tar(delta,manifest["delta_sha256"])
    require(_digest_inventory(original)==expected_base,"base inventory mismatch")
    ops=manifest["operations"]
    require(type(ops) is list and len(ops)<=MAX_OPS,"bounded operation list required")
    files=dict(original); consumed=set()
    for op in ops:
        require(type(op) is dict and type(op.get("op")) is str,"invalid operation shape")
        action=op["op"]
        fields={"add":{"op","path"},"replace":{"op","path","old_sha256"},
                "delete":{"op","path","old_sha256"},"rename":{"op","path","to","old_sha256"}}
        require(action in fields and set(op)==fields[action],"invalid operation fields")
        path=safe_path(op["path"])
        if action=="add":
            require(path not in files,"add path already exists")
        else:
            require(path in files and valid_hash(op["old_sha256"]) and sha(files[path])==op["old_sha256"],
                    "old fixture identity mismatch")
        if action=="delete":del files[path]
        elif action=="rename":
            target=safe_path(op["to"])
            require(target not in files,"rename target already exists")
            files[target]=files.pop(path)
        else:
            require(path in payload and path not in consumed,"missing or reused delta payload")
            consumed.add(path);files[path]=payload[path]
        _no_prefix_conflict(files)
    require(consumed==set(payload),"unclaimed delta payload")
    require(_digest_inventory(files)==expected_final,"final manifest mismatch")
    sqlite_paths=manifest["sqlite_paths"]
    require(type(sqlite_paths) is list and len(sqlite_paths)<=MAX_FILES and all(safe_path(p) in files for p in sqlite_paths)
            and len(set(sqlite_paths))==len(sqlite_paths),"invalid SQLite check scope")
    return files

def _verify_staged(stage,manifest):
    observed={}
    for p in stage.rglob("*"):
        require(not p.is_symlink(),"unexpected stage link")
        if p.is_dir():continue
        require(p.is_file() and p.stat().st_size<=MAX_FILE_BYTES,"unexpected staged file")
        observed[p.relative_to(stage).as_posix()]=sha(p.read_bytes())
    require(observed==manifest["final_files"],"staged bytes differ from final inventory")
    for name in manifest["sqlite_paths"]:
        path=stage/name
        require(not any(Path(str(path)+s).exists() for s in ("-wal","-shm","-journal")),"SQLite sidecar present")
        try:
            with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("PRAGMA query_only=ON")
                budget=iter(range(1000))
                db.set_progress_handler(lambda:next(budget,None) is None,10000)
                require(db.execute("PRAGMA integrity_check(1)").fetchall()==[("ok",)],"SQLite integrity failure")
        except sqlite3.Error:
            raise RestoreRefusal("SQLite fixture check failed") from None
        require(sha(path.read_bytes())==observed[name],"SQLite stage changed")
    return observed

def restore_fixture(base,delta,manifest,destination):
    files=_plan(base,delta,manifest)
    dest=Path(destination).absolute()
    stage=None
    try:
        require(dest.parent.resolve(strict=True)==dest.parent and dest.parent.is_dir(),"ordinary destination parent required")
        require(not dest.exists() and not dest.is_symlink(),"destination already exists")
        stage=Path(tempfile.mkdtemp(prefix=".delta-stage-",dir=dest.parent))
        for name,data in sorted(files.items()):
            path=stage/name; path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as f:f.write(data)
        _verify_staged(stage,manifest)
        require(not dest.exists() and not dest.is_symlink(),"destination already exists")
        # The fixture assumes one publisher in an exclusive disposable parent.
        os.rename(stage,dest)
        stage=None
        return {"status":"SYNTHETIC_RESTORE_VERIFIED","actual_archive_verified":False,
                "final_files":len(files),"sqlite_integrity_checks":len(manifest["sqlite_paths"]),
                "scope":"single_writer_synthetic_uncompressed_tar"}
    except (OSError,RuntimeError):
        raise RestoreRefusal("fixture publication unavailable") from None
    finally:
        if stage is not None:shutil.rmtree(stage)
