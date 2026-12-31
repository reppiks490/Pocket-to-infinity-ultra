#!/usr/bin/env python3
"""Compare two explicit, immutable catalog COPIES by exact stored identity.

Aggregate, snapshot-bound structural evidence only. Not a migration, automatic
remapping, permission, activation or cross-snapshot execution authorization.
"""
import argparse
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from registry_audit import AuditRefusal, require, snapshot, digest_snapshot, valid_identity

MAX_RECORDS = 100_000
MAX_IDENTITY_BYTES = 4096
MAX_TOTAL_IDENTITY_BYTES = 16 * 1024 * 1024


def read_copy(filename):
    path = Path(filename).absolute()
    try:
        before = snapshot(path)
        identities = {}
        by_identity = defaultdict(list)
        size = 0
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA temp_store=MEMORY")
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16 * 1024 * 1024)
            budget = iter(range(1000))
            db.set_progress_handler(lambda: next(budget, None) is None, 50000)
            require(db.execute("SELECT type FROM pragma_table_list WHERE schema='main' AND name='records'").fetchone()==("table",),
                    "ordinary records table required")
            columns={row[1] for row in db.execute("PRAGMA table_info(records)")}
            require({"idx","kind","name"} <= columns, "required record identity columns missing")
            require(db.execute("PRAGMA integrity_check(1)").fetchall()==[("ok",)],
                    "snapshot integrity check failed")
            for idx,kind,name in db.execute("SELECT idx,kind,name FROM records LIMIT ?",(MAX_RECORDS+1,)):
                require(len(identities) < MAX_RECORDS, "record budget exceeded")
                require(type(idx) is int and idx>=0 and idx not in identities,
                        "invalid or duplicate stored record ID")
                require(valid_identity(kind) and valid_identity(name), "malformed stored identity")
                require(len(kind)+len(name)<=MAX_IDENTITY_BYTES, "identity byte budget exceeded")
                encoded_size=len(kind.encode("utf-8"))+len(name.encode("utf-8"))
                require(encoded_size<=MAX_IDENTITY_BYTES, "identity byte budget exceeded")
                size+=encoded_size
                require(size<=MAX_TOTAL_IDENTITY_BYTES, "total identity byte budget exceeded")
                identity=(kind,name)
                identities[idx]=identity
                by_identity[identity].append(idx)
        digest=digest_snapshot(path,before)
        require(snapshot(path)==before,"snapshot changed during comparison read")
        return {"sha256":digest,"bytes":before[2],"records":len(identities)},identities,by_identity,before,path
    except AuditRefusal:
        raise
    except (OSError,sqlite3.Error,ValueError,RuntimeError,AttributeError):
        raise AuditRefusal("snapshot unavailable, malformed, or comparison budget exceeded") from None


def compare(before_file,after_file):
    before,old,old_names,old_stat,old_path=read_copy(before_file)
    after,new,new_names,new_stat,new_path=read_copy(after_file)
    shared=old.keys()&new.keys()
    stable=sum(old[idx]==new[idx] for idx in shared)
    reassigned=len(shared)-stable
    shared_names=old_names.keys()&new_names.keys()
    moves=sum(len(old_names[key])==len(new_names[key])==1 and old_names[key][0]!=new_names[key][0]
              for key in shared_names)
    counts={"stable_ids":stable,"reassigned_ids":reassigned,
            "added_ids":len(new.keys()-old.keys()),"removed_ids":len(old.keys()-new.keys()),
            "moved_unique_identities":moves,
            "ambiguous_identity_groups_before":sum(len(v)>1 for v in old_names.values()),
            "ambiguous_identity_groups_after":sum(len(v)>1 for v in new_names.values())}
    # A two-snapshot receipt must still identify both files after the second
    # read. These are point-in-time stat checks, not a live database guarantee.
    try:
        require(snapshot(old_path)==old_stat and snapshot(new_path)==new_stat,
                "snapshot changed across comparison")
    except OSError:
        raise AuditRefusal("snapshot changed across comparison") from None
    review=(not old or any(counts[k] for k in ("reassigned_ids","removed_ids",
            "moved_unique_identities","ambiguous_identity_groups_before","ambiguous_identity_groups_after")))
    return {"schema_version":1,"before":before,"after":after,"counts":counts,
            "status":"REVIEW" if review else "PREVIOUS_NUMERIC_BINDINGS_PRESERVED",
            "scope":"stored_record_identity_only","counts_may_overlap":True,
            "cross_snapshot_invocation_authorized":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before",type=Path)
    parser.add_argument("after",type=Path)
    args=parser.parse_args()
    try:
        result=compare(args.before,args.after)
    except AuditRefusal as exc:
        print(json.dumps({"schema_version":1,"status":"REFUSED","reason":str(exc)}))
        return 4
    print(json.dumps(result,sort_keys=True))
    return 3 if result["status"]=="REVIEW" else 0

if __name__=="__main__":
    raise SystemExit(main())
