"""Exact stored declaration metadata history for explicitly supplied copies.

Status and entrypoint are claims, not execution permission; report counts and
snapshot fingerprints only. Do not use with live registry or actual private data.
"""
from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
import registry_audit as audit
import registry_version_audit as history
import registry_compatibility as compat

MAX_FIELD_BYTES=4096
MAX_METADATA_BYTES=16*1024*1024


def _fingerprint(value,*,status=False):
    if value is None:return None,0
    audit.require(type(value) is str and len(value)<=MAX_FIELD_BYTES,"malformed declaration metadata")
    if status:audit.require(audit.valid_identity(value),"malformed declaration status")
    data=value.encode("utf-8")
    audit.require(len(data)<=MAX_FIELD_BYTES and "\x00" not in value,"declaration metadata bound")
    return hashlib.sha256(data).digest(),len(data)


def _read_declarations(filename):
    path=Path(filename).absolute()
    try:
        before=audit.snapshot(path)
        values=None;null_rows=0
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA temp_store=MEMORY")
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,16*1024*1024)
            budget=iter(range(1000))
            db.set_progress_handler(lambda:next(budget,None) is None,50000)
            table=db.execute("SELECT type FROM pragma_table_list WHERE schema='main' AND name='invoke_registry'").fetchone()
            if table==("table",):
                cols={row[1] for row in db.execute("PRAGMA table_info(invoke_registry)")}
                if {"idx","invoke_status","entrypoint"}<=cols:
                    values={};size=0
                    for idx,status,entry in db.execute("SELECT idx,invoke_status,entrypoint FROM invoke_registry LIMIT ?",(history.MAX_RECORDS+1,)):
                        audit.require(len(values)<history.MAX_RECORDS and type(idx) is int and idx>=0 and idx not in values,
                                      "invalid declaration identity or record budget")
                        sh,sb=_fingerprint(status,status=True);eh,eb=_fingerprint(entry)
                        size+=sb+eb
                        audit.require(size<=MAX_METADATA_BYTES,"declaration metadata budget")
                        null_rows+=sh is None or eh is None
                        values[idx]=(sh,eh)
        measured=audit.digest_snapshot(path,before)
        audit.require(audit.snapshot(path)==before,"snapshot changed during declaration read")
        return measured,values,null_rows
    except audit.AuditRefusal:raise
    except (OSError,sqlite3.Error,ValueError,RuntimeError,AttributeError):
        raise audit.AuditRefusal("declaration snapshot unavailable or malformed") from None


def compare_declarations(files):
    audit.require(type(files) in (tuple,list) and 2<=len(files)<=history.MAX_HISTORY_SNAPSHOTS,"bounded ordered copies required")
    try:
        paths=[Path(path).absolute() for path in files]
        before=[audit.snapshot(path) for path in paths]
    except (OSError,TypeError,ValueError,RuntimeError):
        raise audit.AuditRefusal("declaration snapshot unavailable") from None
    compatibility=compat.compare_compatibility(paths)
    stages=[];previous=None;first=None;changed_status=set();changed_entry=set();removed=set();added=set()
    for index,(path,stage) in enumerate(zip(paths,compatibility["stages"])):
        digest,current,nulls=_read_declarations(path)
        audit.require(digest==stage["sha256"],"declaration and compatibility snapshot mismatch")
        stages.append({"sha256":digest,"declaration_status":"UNVERIFIED" if current is None or nulls else "OBSERVED",
                       "stored_declaration_rows":None if current is None else len(current),"null_metadata_rows":None if current is None else nulls})
        if index==0:first=current
        if previous is not None and current is not None:
            removed.update(previous.keys()-current.keys());added.update(current.keys()-previous.keys())
            for idx in previous.keys()&current.keys():
                old,new=previous[idx],current[idx]
                if old[0] is not None and new[0] is not None and old[0]!=new[0]:changed_status.add(idx)
                if old[1] is not None and new[1] is not None and old[1]!=new[1]:changed_entry.add(idx)
        previous=current
    try:
        audit.require(all(audit.snapshot(p)==s for p,s in zip(paths,before)),"snapshot changed across declaration review")
    except OSError:
        raise audit.AuditRefusal("snapshot changed across declaration review") from None
    restored=0
    if first is not None and previous is not None:
        restored=sum(idx in first and idx in previous and first[idx]==previous[idx] and None not in first[idx]
                     for idx in changed_status|changed_entry)
    counts={"status_changed_ids":len(changed_status),"entrypoint_changed_ids":len(changed_entry),
            "added_declaration_ids":len(added),"removed_declaration_ids":len(removed),
            "endpoint_restored_after_change_ids":restored,
            "unverified_stages":sum(s["declaration_status"]=="UNVERIFIED" for s in stages)}
    review=compatibility["status"]!="OBSERVED_STRUCTURE_AND_HISTORY_CHECKED" or any(counts.values())
    return {"status":"REVIEW" if review else "OBSERVED_DECLARATIONS_CHECKED",
            "scope":"exact_stored_declaration_metadata_at_supplied_checkpoints_only",
            "stages":stages,"counts":counts,"counts_may_overlap":True,"compatibility_status":compatibility["status"],
            "chronology_authenticated":False,"invocation_authorized":False,"execution_authorized":False}
