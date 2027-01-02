"""Small generated base/delta tar replay model, not a production archive restorer.

Uncompressed synthetic tar bytes only. Single-writer disposable destination;
no live body, links, opaque archive, deployment or runtime activation.
"""
from contextlib import closing
import hashlib
import io
import json
import os
from pathlib import Path,PurePosixPath
import re
import shutil
import sqlite3
import stat
import tarfile
import tempfile

MAX_ARCHIVE_BYTES=8*1024*1024
MAX_STAGED_BYTES=MAX_ARCHIVE_BYTES
MAX_FILE_BYTES=1024*1024
MAX_FILES=64
MAX_OPS=128
HASH=re.compile(r"[0-9a-f]{64}\Z")
IDENTIFIER=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}\Z")
SQL_TYPES={"INTEGER","TEXT","REAL","BLOB","NUMERIC",""}
RESERVED_COMPONENTS={"CON","PRN","AUX","NUL","CONIN$","CONOUT$"} | {
    prefix+str(i) for prefix in ("COM","LPT") for i in range(1,10)}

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
    # Conservative portable fixture namespace: refuse drive/stream syntax,
    # reserved device components and names subject to Windows normalization.
    require(all(not any(c in '<>:"|?*' for c in part) and not part.endswith((".", " "))
                and part.split(".",1)[0].rstrip(" ").upper() not in RESERVED_COMPONENTS
                for part in p.parts),"nonportable fixture path")
    return name

def _no_prefix_conflict(files):
    keys=set(files)
    canonical={}
    for name in keys:
        parts=PurePosixPath(name).parts
        # Include inferred directories, so Data/a and data/b cannot silently
        # merge into one directory on a case-insensitive target.
        for i in range(1,len(parts)+1):
            prefix="/".join(parts[:i])
            key=prefix.lower()
            require(key not in canonical or canonical[key]==prefix,
                    "case-aliased fixture path")
            canonical[key]=prefix
        require(not any("/".join(parts[:i]) in keys for i in range(1,len(parts))),"file/directory conflict")
    require(len(keys)<=MAX_FILES,"fixture file limit")
    require(sum(map(len,files.values()))<=MAX_ARCHIVE_BYTES,"fixture byte budget")

class _FixtureMember(tarfile.TarInfo):
    """Refuse nonordinary raw member types before tarfile expands metadata."""
    def _proc_member(self, archive):
        require(self.type in (tarfile.REGTYPE, tarfile.AREGTYPE),
                "nonordinary fixture tar header")
        return super()._proc_member(archive)


def _read_tar(data,digest):
    require(type(data) is bytes and 0<len(data)<=MAX_ARCHIVE_BYTES and valid_hash(digest) and sha(data)==digest,
            "fixture archive digest or bound mismatch")
    files={}
    try:
        with tarfile.open(fileobj=io.BytesIO(data),mode="r:",tarinfo=_FixtureMember) as t:
            for member in t:
                # Raw generated path fields end at their first NUL. Validate
                # from exact member offset rather than relying on version-
                # dependent TarInfo parsing hooks. USTAR prefix is a path;
                # GNU-specific header bytes are a different profile.
                raw_header=data[member.offset:member.offset+tarfile.BLOCKSIZE]
                require(len(raw_header)==tarfile.BLOCKSIZE,"truncated fixture header")
                require(raw_header[257:265] in (b"ustar\0"+b"00",b"ustar  \0"),
                        "unrecognized fixture TAR magic or version")
                # The generated regular-member profile has no link target.
                require(not any(raw_header[157:257]),"nonempty regular fixture TAR link field")
                # Owner/group fields are metadata, not path authority, but
                # the generated profile cannot hide bytes after their NUL.
                fields=[raw_header[:100],raw_header[265:297],raw_header[297:329]]
                if raw_header[257:263]==b"ustar\0":
                    fields.append(raw_header[345:500])
                    require(not any(raw_header[500:512]),"nonzero reserved USTAR header bytes")
                else:
                    # The generated GNU regular profile has no old GNU
                    # extension, sparse map, or auxiliary metadata fields.
                    require(not any(raw_header[345:512]),"nonzero GNU regular fixture extension bytes")
                for field in fields:
                    stop=field.find(b"\0")
                    require(stop<0 or not any(field[stop:]),"nonzero fixture TAR text field padding")
                # Octal text fields may be NUL/space padded (checksum
                # normally uses a NUL then space), but never hide a suffix.
                # GNU base-256 is a separate fully interpreted binary form.
                numeric_fields=((100,108),(108,116),(116,124),(124,136),(136,148),(148,156),(329,337),(337,345))
                for start,stop in numeric_fields:
                    field=raw_header[start:stop]
                    if field[0] in (0x80,0xff):continue
                    nul=field.find(b"\0")
                    require(nul<0 or all(c in (0,32) for c in field[nul:]),"nonpadding fixture TAR numeric suffix")
                path=safe_path(member.name)
                require(member.isreg() and path not in files and 0<=member.size<=MAX_FILE_BYTES and len(files)<MAX_FILES,
                        "unsupported or duplicate fixture tar member")
                stream=t.extractfile(member)
                require(stream is not None,"missing fixture bytes")
                with stream:payload=stream.read(MAX_FILE_BYTES+1)
                require(len(payload)==member.size,"fixture member byte count mismatch")
                # Generated fixture TAR uses zero padding between members.
                # Do not certify bytes silently discarded by the TAR reader.
                end_data=member.offset_data+member.size
                end_block=((end_data+tarfile.BLOCKSIZE-1)//tarfile.BLOCKSIZE)*tarfile.BLOCKSIZE
                require(0<=end_data<=end_block<=len(data)
                        and not any(memoryview(data)[end_data:end_block]),
                        "nonzero or truncated fixture member padding")
                files[path]=payload
            # tarfile may stop at the first zero header or tolerate a
            # truncated end. A generated stream is closed only when the
            # remaining input is aligned, contains both required zero
            # blocks, and contains nothing but zero padding.
            end=t.offset
            require(0<=end<=len(data) and end%tarfile.BLOCKSIZE==0
                    and len(data)%tarfile.BLOCKSIZE==0
                    and len(data)-end>=2*tarfile.BLOCKSIZE
                    and not any(memoryview(data)[end:]),
                    "fixture tar stream not closed")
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
    fields={"scope","base_sha256","delta_sha256","base_files","operations","final_files","sqlite_paths"}
    require(type(manifest) is dict and set(manifest) in (fields,fields|{"sqlite_contracts"})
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
    _validate_sqlite_contracts(manifest)
    require(sum(map(len,files.values()))<=MAX_STAGED_BYTES,"final staged byte budget exceeded")
    return files

def _identifier(value):
    return type(value) is str and IDENTIFIER.fullmatch(value) is not None

def _validate_sqlite_contracts(manifest):
    contracts=manifest.get("sqlite_contracts",{})
    require(type(contracts) is dict and set(contracts)<=set(manifest["sqlite_paths"]),
            "SQLite schema contract outside checked scope")
    for tables in contracts.values():
        require(type(tables) is list and 0<len(tables)<=32,"bounded SQLite table contracts required")
        seen=set()
        for table in tables:
            require(type(table) is dict and set(table)=={"table","columns","rows"} and _identifier(table["table"])
                    and table["table"] not in seen and type(table["rows"]) is int and 0<=table["rows"]<=1000000,
                    "invalid SQLite table contract")
            seen.add(table["table"])
            columns=table["columns"]
            require(type(columns) is list and 0<len(columns)<=64,"bounded SQLite columns required")
            names=set()
            for c in columns:
                require(type(c) is dict and set(c)=={"name","type","notnull","pk"} and _identifier(c["name"])
                        and c["name"] not in names and type(c["type"]) is str and c["type"] in SQL_TYPES
                        and type(c["notnull"]) is bool and type(c["pk"]) is int and 0<=c["pk"]<=64,
                        "invalid SQLite column contract")
                names.add(c["name"])
    return contracts

def _check_schema(db,tables):
    for table in tables:
        name=table["table"]
        require(db.execute("SELECT type FROM pragma_table_list WHERE schema='main' AND name=?",(name,)).fetchone()==("table",),
                "ordinary fixture table required")
        actual=[]
        for column,kind,notnull,pk,hidden in db.execute('SELECT name,type,"notnull",pk,hidden FROM pragma_table_xinfo(?) ORDER BY cid',(name,)):
            require(hidden==0,"hidden SQLite column not covered")
            actual.append({"name":column,"type":kind,"notnull":bool(notnull),"pk":pk})
        require(actual==table["columns"],"SQLite fixture schema mismatch")
        # Names were restricted to simple ASCII identifiers before staging.
        count=db.execute('SELECT count(*) FROM "'+name+'"').fetchone()[0]
        require(count==table["rows"],"SQLite fixture row count mismatch")

def _staged_identity(info):
    return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns,info.st_nlink)


def _read_staged_file(path,info):
    require(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size<=MAX_FILE_BYTES,
            "unexpected staged file or link")
    flags=os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0)
    fd=os.open(path,flags)
    with os.fdopen(fd,"rb") as f:
        before=os.fstat(f.fileno())
        require(stat.S_ISREG(before.st_mode) and _staged_identity(before)==_staged_identity(info),
                "staged file changed before readback")
        data=f.read(MAX_FILE_BYTES+1)
        require(len(data)==info.st_size and _staged_identity(os.fstat(f.fileno()))==_staged_identity(info),
                "staged file changed during readback")
    require(_staged_identity(path.lstat())==_staged_identity(info),"staged file changed after readback")
    return data


def _read_staged_inventory(stage,manifest):
    observed={};directories=set();total=0
    expected_dirs={str(parent) for name in manifest["final_files"] for parent in PurePosixPath(name).parents if str(parent)!="."}
    for p in stage.rglob("*"):
        info=p.lstat()
        name=p.relative_to(stage).as_posix()
        if stat.S_ISDIR(info.st_mode):
            require(name in expected_dirs,"unexpected staged directory")
            directories.add(name);continue
        require(stat.S_ISREG(info.st_mode) and info.st_nlink==1
                and name in manifest["final_files"] and info.st_size<=MAX_FILE_BYTES,
                "unexpected staged file or link")
        require(info.st_size<=MAX_STAGED_BYTES-total,"staged byte budget exceeded")
        data=_read_staged_file(p,info)
        total+=len(data)
        require(total<=MAX_STAGED_BYTES,"staged byte budget exceeded")
        observed[name]=sha(data)
    require(observed==manifest["final_files"] and directories==expected_dirs,"staged file/directory inventory mismatch")
    return observed

def _verify_staged(stage,manifest):
    observed=_read_staged_inventory(stage,manifest)
    foreign_key_constraints=0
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
                # integrity_check excludes declared referential constraints.
                # Refuse orphaned rows, and count constraints rather than
                # component columns so a vacuous check is distinguishable.
                require(db.execute("PRAGMA foreign_key_check").fetchone() is None,
                        "SQLite foreign key integrity failure")
                foreign_key_constraints+=db.execute("""
                    SELECT count(*) FROM (
                      SELECT t.name,f.id FROM pragma_table_list t
                      JOIN pragma_foreign_key_list(t.name,'main') f
                      WHERE t.schema='main' AND t.type='table'
                      GROUP BY t.name,f.id)
                """).fetchone()[0]
                _check_schema(db,manifest.get("sqlite_contracts",{}).get(name,[]))
        except sqlite3.Error:
            raise RestoreRefusal("SQLite fixture check failed") from None
        require(sha(_read_staged_file(path,path.lstat()))==observed[name],"SQLite stage changed")
    return observed,foreign_key_constraints

def _manifest_digest(value):
    # Bound and type-check the ordinary caller shape before canonical hashing.
    # The exact valid fixture profile has no text component above 256 chars.
    pending=[(value,0)]
    seen=0
    while pending:
        obj,depth=pending.pop();seen+=1
        require(depth<=12 and seen<=1_500_000,"fixture manifest shape budget")
        if type(obj) is dict:
            require(2*len(obj)+len(pending)+seen<=1_500_000,"fixture manifest node budget")
            for key,child in obj.items():
                require(type(key) is str,"ordinary manifest key required")
                pending.append((key,depth+1));pending.append((child,depth+1))
        elif type(obj) is list:
            require(len(obj)+len(pending)+seen<=1_500_000,"fixture manifest node budget")
            pending.extend((child,depth+1) for child in obj)
        elif type(obj) is str:
            require(len(obj)<=256,"fixture manifest text budget")
            try:obj.encode("utf-8")
            except UnicodeError:raise RestoreRefusal("invalid fixture manifest text") from None
        elif type(obj) is int:
            require(-10**12<=obj<=10**12,"fixture manifest integer budget")
        else:
            require(type(obj) in (bool,type(None)),"ordinary fixture manifest required")
    try:
        digest=hashlib.sha256();size=0
        encoder=json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
        for part in encoder.iterencode(value):
            raw=part.encode("ascii");size+=len(raw)
            require(size<=MAX_ARCHIVE_BYTES,"fixture manifest byte budget")
            digest.update(raw)
        return digest.hexdigest()
    except (ValueError,TypeError,UnicodeError,RecursionError):
        raise RestoreRefusal("fixture manifest cannot be canonically encoded") from None

def _root_identity(path):
    info=path.lstat()
    require(stat.S_ISDIR(info.st_mode),"ordinary stage root required")
    return info.st_dev,info.st_ino

def restore_fixture(base,delta,manifest,destination,*,trusted_manifest_sha256=None):
    """Single-writer fixture; a supplied digest pin is not authenticated truth."""
    require(trusted_manifest_sha256 is None or valid_hash(trusted_manifest_sha256),
            "invalid fixture manifest pin")
    manifest_digest=_manifest_digest(manifest)
    require(trusted_manifest_sha256 is None or manifest_digest==trusted_manifest_sha256,
            "fixture manifest pin mismatch")
    files=_plan(base,delta,manifest)
    require(_manifest_digest(manifest)==manifest_digest,"fixture manifest changed during planning")
    base_digest=manifest["base_sha256"];delta_digest=manifest["delta_sha256"]
    dest=Path(destination).absolute()
    stage=None
    stage_identity=None
    try:
        require(dest.parent.resolve(strict=True)==dest.parent and dest.parent.is_dir(),"ordinary destination parent required")
        require(not dest.exists() and not dest.is_symlink(),"destination already exists")
        stage=Path(tempfile.mkdtemp(prefix=".delta-stage-",dir=dest.parent))
        stage_identity=_root_identity(stage)
        for name,data in sorted(files.items()):
            path=stage/name; path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as f:f.write(data)
        require(_root_identity(stage)==stage_identity,"stage root changed")
        observed,foreign_key_constraints=_verify_staged(stage,manifest)
        require(_root_identity(stage)==stage_identity,"stage root changed")
        require(_manifest_digest(manifest)==manifest_digest,"fixture manifest changed before publication")
        # Recheck all ordinary files, directory closure and single-link identity
        # after SQLite checks, immediately before the single-writer publish.
        # This is not a concurrency-safe filesystem or durable commit protocol.
        require(_read_staged_inventory(stage,manifest)==observed,"staged inventory changed before publication")
        require(_manifest_digest(manifest)==manifest_digest,"fixture manifest changed before publication")
        staged_inventory_digest=_manifest_digest(observed)
        require(not dest.exists() and not dest.is_symlink(),"destination already exists")
        # The fixture assumes one publisher in an exclusive disposable parent.
        require(_root_identity(stage)==stage_identity,"stage root changed")
        os.rename(stage,dest)
        stage=None
        return {"status":"SYNTHETIC_RESTORE_VERIFIED","actual_archive_verified":False,
                "manifest_sha256":manifest_digest,"manifest_pin_verified":trusted_manifest_sha256 is not None,
                "verified_base_sha256":base_digest,"verified_delta_sha256":delta_digest,
                "verified_staged_inventory_sha256":staged_inventory_digest,
                "source_authenticity_verified":False,"durable_publication_verified":False,
                "final_files":len(files),"sqlite_integrity_checks":len(manifest["sqlite_paths"]),
                "sqlite_foreign_key_checks":len(manifest["sqlite_paths"]),
                "sqlite_declared_foreign_key_constraints":foreign_key_constraints,
                "sqlite_schema_contract_checks":sum(len(tables) for tables in manifest.get("sqlite_contracts",{}).values()),
                "scope":"single_writer_synthetic_uncompressed_tar"}
    except (OSError,RuntimeError):
        raise RestoreRefusal("fixture publication unavailable") from None
    finally:
        if stage is not None:
            # Do not recursively remove a different directory now occupying
            # this path. A symlink itself can be unlinked without following it.
            try:info=stage.lstat()
            except FileNotFoundError:pass
            else:
                if stat.S_ISLNK(info.st_mode):stage.unlink()
                elif stat.S_ISDIR(info.st_mode) and (info.st_dev,info.st_ino)==stage_identity:
                    shutil.rmtree(stage)
