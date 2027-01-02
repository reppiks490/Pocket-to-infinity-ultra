#!/usr/bin/env python3
"""Read-only structural reconciliation for an explicitly supplied, checkpointed catalog COPY.

Not a migration, activation, license, or execution check. Returns aggregate counts
and a local snapshot digest; treat the digest as project data.
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
import re
from pathlib import Path
import sqlite3
import stat

TABLES = {"records": {"idx", "kind", "name"},
          "invoke_registry": {"idx", "kind", "name"},
          "ref_install": {"idx"}}
VALID = "typeof(idx)='integer' AND idx>=0"
MAX_SCHEMA_OBJECTS = 2048
MAX_SCHEMA_BYTES = 1024 * 1024
IDENTITY_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")

class AuditRefusal(ValueError):
    pass

def require(condition, reason):
    if not condition:
        raise AuditRefusal(reason)

def snapshot(path):
    require(path.resolve(strict=True) == path, "use a regular, non-symlink snapshot")
    info = path.stat()
    require(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= 512 * 1024 * 1024,
            "snapshot must be a regular file of at most 512 MiB")
    require(not any(os.path.lexists(str(path) + suffix) for suffix in ("-wal", "-journal", "-shm")),
            "snapshot must be a checkpointed offline copy")
    return identity(info)

def identity(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def digest_snapshot(path, expected):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        require(stat.S_ISREG(info.st_mode) and identity(info) == expected, "snapshot changed before hashing")
        remaining = info.st_size
        digest = hashlib.sha256()
        while block := source.read(min(1 << 20, remaining + 1)):
            remaining -= len(block)
            require(remaining >= 0, "snapshot grew during hashing")
            digest.update(block)
        require(remaining == 0 and identity(os.fstat(source.fileno())) == expected, "snapshot changed during hashing")
        return digest.hexdigest()

MAX_ID_PIN_ROWS=100_000


def id_set_digest(ids):
    """Canonical bounded ID-set fingerprint, not source or route authority."""
    require(len(ids)<=MAX_ID_PIN_ROWS,"ID set work budget exceeded")
    require(all(type(x) is int and 0<=x<2**63 for x in ids),"invalid ID set member")
    ordered=sorted(ids)
    h=hashlib.sha256(b"pocket-registry-id-set-v1\0")
    prior=-1
    for idx in ordered:
        require(type(idx) is int and prior<idx<2**63,"invalid or duplicate ID set member")
        h.update(idx.to_bytes(8,"big"));prior=idx
    return h.hexdigest()


def identity_projection_digest(rows):
    """Bounded canonical sorted (ID, kind, name) observation; not authority."""
    h=hashlib.sha256(b"pocket-registry-identity-projection-v1\0")
    prior=-1
    total=0
    for count,(idx,kind,name) in enumerate(rows,1):
        require(count<=MAX_ID_PIN_ROWS,"identity projection row budget exceeded")
        require(type(idx) is int and prior<idx<2**63,"invalid or unordered projection ID")
        require(valid_identity(kind) and valid_identity(name),"invalid projection identity")
        require(len(kind)+len(name)<=4096,"projection identity byte budget exceeded")
        a,b=kind.encode("utf-8"),name.encode("utf-8")
        size=len(a)+len(b)
        total+=size
        require(size<=4096 and total<=16*1024*1024,"projection identity byte budget exceeded")
        h.update(idx.to_bytes(8,"big"))
        for value in (a,b):
            h.update(len(value).to_bytes(4,"big"));h.update(value)
        prior=idx
    return h.hexdigest()


def valid_identity(value):
    # Unlike SQLite trim(), str.strip() includes Unicode whitespace.
    return int(isinstance(value, str) and bool(value.strip())
               and IDENTITY_CONTROL.search(value) is None)


def decimal_name_selector(value):
    """Name-only grammar diagnostic; neither ID target existence nor permission."""
    if not valid_identity(value) or not value.isdecimal():
        return 0
    return 1 if value.isascii() and len(value)<=18 else 2


def scoped_schema(db):
    """Fingerprint exact stored DDL, not semantic equivalence or trust.

    Include table-owned indexes and triggers, but not unrelated objects.
    Never return SQL, object names, or execute DDL from the snapshot.
    """
    digest = hashlib.sha256()
    count = size = 0
    for row in db.execute("""
        SELECT type,name,tbl_name,sql FROM main.sqlite_schema
        WHERE tbl_name COLLATE BINARY IN ('records','invoke_registry','ref_install')
          AND type IN ('table','index','trigger')
        ORDER BY type COLLATE BINARY,name COLLATE BINARY,tbl_name COLLATE BINARY
        LIMIT ?
    """, (MAX_SCHEMA_OBJECTS + 1,)):
        count += 1
        require(count <= MAX_SCHEMA_OBJECTS, "schema object budget exceeded")
        # SQLite's NULL SQL for automatic indexes remains a distinct value.
        encoded = json.dumps(row,ensure_ascii=True,separators=(",", ":")).encode("ascii")
        size += len(encoded)
        require(size <= MAX_SCHEMA_BYTES, "schema byte budget exceeded")
        digest.update(encoded + b"\n")
    require(count >= len(TABLES), "required schema inventory missing")
    return {"sha256":digest.hexdigest(),"objects":count,
            "scope":"exact_table_owned_ddl_only","semantic_equivalence_verified":False}


def audit(filename):
    path = Path(filename).absolute()
    try:
        before = snapshot(path)
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA temp_store=MEMORY")
            db.create_function("valid_identity", 1, valid_identity, deterministic=True)
            db.create_function("decimal_name_selector", 1, decimal_name_selector, deterministic=True)
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16 * 1024 * 1024)
            budget = iter(range(1000))
            db.set_progress_handler(lambda: next(budget, None) is None, 50000)
            kinds = dict(db.execute("SELECT name,type FROM pragma_table_list WHERE schema='main'"))
            for table, columns in TABLES.items():
                require(kinds.get(table) == "table", "required ordinary table missing")
                actual = {r[1] for r in db.execute(f"PRAGMA table_info({table})")}
                require(columns <= actual, "required columns missing")
            # Required-table counts can agree while an unread page is corrupt.
            # A structurally valid index page can still reference the wrong key.
            # The existing progress budget also bounds the full index check.
            require(db.execute("PRAGMA integrity_check(1)").fetchall() == [("ok",)],
                    "snapshot integrity check failed")
            # Check declared relationships without returning table names, row IDs
            # or the full list of violations from a malformed database.
            require(db.execute("PRAGMA foreign_key_check").fetchone() is None,
                    "snapshot foreign key integrity check failed")
            # Count distinct declared relationships, not component columns.
            # A successful check with zero declarations is vacuous.
            fk_constraints = db.execute("""
                SELECT count(*) FROM (
                  SELECT t.name,f.id FROM pragma_table_list t
                  JOIN pragma_foreign_key_list(t.name,'main') f
                  WHERE t.schema='main' AND t.type='table'
                  GROUP BY t.name,f.id
                )""").fetchone()[0]
            schema = scoped_schema(db)
            counts = {}
            projection_pin=None
            for table in TABLES:
                rows, distinct, invalid = db.execute(
                    f"SELECT count(*),count(DISTINCT CASE WHEN {VALID} THEN idx END),"
                    f"count(*) FILTER(WHERE NOT ({VALID}) OR idx IS NULL) FROM {table}").fetchone()
                dup, surplus = db.execute(
                    f"SELECT count(*),coalesce(sum(n-1),0) FROM (SELECT count(*) n FROM {table} "
                    f"WHERE {VALID} GROUP BY idx HAVING count(*)>1)").fetchone()
                row = {"rows": rows, "distinct_valid_ids": distinct, "invalid_id_rows": invalid,
                       "duplicate_ids": dup, "duplicate_surplus_rows": surplus}
                # Only exact unique valid-ID observations have a pin. An
                # invalid or over-budget table is not an empty ID set.
                row["id_set_sha256"]=None
                if rows==distinct and rows<=MAX_ID_PIN_ROWS:
                    ids=[idx for (idx,) in db.execute(f"SELECT idx FROM {table} ORDER BY idx LIMIT ?",(MAX_ID_PIN_ROWS+1,))]
                    require(len(ids)==rows,"structural ID set count disagrees")
                    row["id_set_sha256"]=id_set_digest(ids)
                if table != "ref_install":
                    row["invalid_identity_rows"] = db.execute(
                        f"SELECT count(*) FROM {table} WHERE NOT valid_identity(kind) "
                        "OR NOT valid_identity(name)").fetchone()[0]
                if table=="records":
                    if row["id_set_sha256"] is not None and not row["invalid_identity_rows"]:
                        # An individually valid structural observation may be
                        # too large for the history-compatible identity pin.
                        try:
                            projection_pin=identity_projection_digest(
                                db.execute("SELECT idx,kind,name FROM records ORDER BY idx LIMIT ?",(MAX_ID_PIN_ROWS+1,)))
                        except AuditRefusal:
                            pass
                counts[table] = row
            # Current numeric CLI lookup accepts at most 18 ASCII digits.
            # SQLite can store larger valid IDs; report addressability without
            # classifying those storage identities as invalid or executing them.
            max_numeric_id = 999999999999999999
            above = {}
            for table, label in (("records", "record"), ("invoke_registry", "invoke")):
                above[label+"_ids_above_limit"] = db.execute(
                    f"SELECT count(DISTINCT idx) FROM {table} WHERE {VALID} AND idx>?",
                    (max_numeric_id,)).fetchone()[0]
            numeric_lookup = {"max_ascii_digits": 18, **above,
                              "status": "limited" if any(above.values()) else "within_limit"}
            relations = {}
            for child, label in (("invoke_registry", "invoke"), ("ref_install", "ref")):
                relations[label + "_matched_ids"] = db.execute(
                    f"SELECT count(*) FROM (SELECT idx FROM {child} WHERE {VALID} "
                    f"INTERSECT SELECT idx FROM records WHERE {VALID})").fetchone()[0]
                relations[label + "_orphan_ids"] = db.execute(
                    f"SELECT count(*) FROM (SELECT idx FROM {child} WHERE {VALID} "
                    f"EXCEPT SELECT idx FROM records WHERE {VALID})").fetchone()[0]
            relations["records_without_invoke_ids"] = db.execute(
                f"SELECT count(*) FROM (SELECT idx FROM records WHERE {VALID} "
                f"EXCEPT SELECT idx FROM invoke_registry WHERE {VALID})").fetchone()[0]
            # Reduce typed identities before comparison. A raw pairwise join
            # can exhaust the audit budget for a single heavily duplicated ID.
            # A common ID mismatches iff the union of exact identities has >1.
            relations["invoke_identity_mismatch_ids"] = db.execute(
                "WITH common AS (SELECT idx FROM records WHERE " + VALID +
                " INTERSECT SELECT idx FROM invoke_registry WHERE " + VALID + "), "
                "identities AS (SELECT idx,typeof(kind),CAST(kind AS BLOB),typeof(name),CAST(name AS BLOB) "
                "FROM records WHERE " + VALID +
                " UNION SELECT idx,typeof(kind),CAST(kind AS BLOB),typeof(name),CAST(name AS BLOB) "
                "FROM invoke_registry WHERE " + VALID + ") "
                "SELECT count(*) FROM (SELECT idx FROM identities WHERE idx IN (SELECT idx FROM common) "
                "GROUP BY idx HAVING count(*)>1)").fetchone()[0]
            # Keep route and reference coverage separate. A duplicate conflicting
            # ID can belong to both groups; disclose that overlap rather than
            # imply they partition an invalid snapshot.
            bound_ids = f"SELECT idx FROM records WHERE {VALID} AND kind COLLATE BINARY IN ('local','remote')"
            ref_ids = f"SELECT idx FROM records WHERE {VALID} AND valid_identity(kind) AND kind COLLATE BINARY NOT IN ('local','remote')"
            coverage = {
                "bound_record_ids": db.execute(f"SELECT count(*) FROM (SELECT DISTINCT idx FROM ({bound_ids}))").fetchone()[0],
                "bound_without_invoke_ids": db.execute(f"SELECT count(*) FROM ({bound_ids} EXCEPT SELECT idx FROM invoke_registry WHERE {VALID})").fetchone()[0],
                "reference_record_ids": db.execute(f"SELECT count(*) FROM (SELECT DISTINCT idx FROM ({ref_ids}))").fetchone()[0],
                "reference_without_ref_ids": db.execute(f"SELECT count(*) FROM ({ref_ids} EXCEPT SELECT idx FROM ref_install WHERE {VALID})").fetchone()[0],
                "bound_reference_overlap_ids": db.execute(f"SELECT count(*) FROM ({bound_ids} INTERSECT {ref_ids})").fetchone()[0],
            }
            # Name ambiguity is informational: numeric IDs still resolve distinctly.
            # BLOB grouping preserves exact identity even under catalog NOCASE collations.
            name_resolution = {}
            for table, label, scope in (
                ("invoke_registry", "invoke", ""),
                ("records", "bound", " AND kind COLLATE BINARY IN ('local','remote')"),
            ):
                name_resolution["ambiguous_" + label + "_names"] = db.execute(
                    f"SELECT count(*) FROM (SELECT CAST(name AS BLOB) FROM {table} "
                    f"WHERE {VALID} AND valid_identity(name){scope} "
                    f"GROUP BY CAST(name AS BLOB) HAVING count(DISTINCT idx)>1)").fetchone()[0]
            # Invocation lookup counts all valid base record names, not just
            # bound records. Separate reference collisions from invoke-table
            # ambiguity (exact bytes, regardless of declared collation).
            name_resolution["invoke_names_with_base_collision"] = db.execute(
                "WITH base AS (SELECT CAST(name AS BLOB) n FROM records WHERE " + VALID +
                " AND valid_identity(name) GROUP BY CAST(name AS BLOB) HAVING count(DISTINCT idx)>1), "
                "inv AS (SELECT DISTINCT CAST(name AS BLOB) n FROM invoke_registry WHERE " + VALID +
                " AND valid_identity(name)) SELECT count(*) FROM base JOIN inv USING(n)").fetchone()[0]
            name_selector = {"scope":"exact_stored_names_vs_cli_selector_grammar",
                             "target_id_resolution_verified":False}
            for table,label in (("records","record"),("invoke_registry","invoke")):
                numeric,rejected=db.execute(
                    f"""SELECT count(DISTINCT CASE WHEN decimal_name_selector(name)=1 THEN CAST(name AS BLOB) END),
                               count(DISTINCT CASE WHEN decimal_name_selector(name)=2 THEN CAST(name AS BLOB) END)
                        FROM {table} WHERE {VALID}""").fetchone()
                name_selector[label+"_decimal_names_as_numeric_ids"]=numeric
                name_selector[label+"_decimal_names_rejected"]=rejected
                # CLI get and invoke reserve the literal, case-sensitive
                # ultra. prefix for the local surface before catalog lookup.
                name_selector[label+"_reserved_local_namespace_names"]=db.execute(
                    f"SELECT count(DISTINCT CAST(name AS BLOB)) FROM {table} WHERE {VALID} "
                    "AND valid_identity(name) AND substr(name,1,6) COLLATE BINARY='ultra.'").fetchone()[0]
            name_selector["status"]="limited" if any(v for k,v in name_selector.items() if k.endswith(("_numeric_ids","_rejected","_reserved_local_namespace_names"))) else "within_decimal_grammar"
        measured = digest_snapshot(path, before)
        require(snapshot(path) == before, "snapshot changed during audit")
        issues = counts["records"]["rows"] == 0 or any(row.get(k,0) for row in counts.values()
                     for k in ("invalid_id_rows","duplicate_ids","invalid_identity_rows"))
        issues |= any(v for k,v in relations.items() if not k.endswith("_matched_ids"))
        issues |= any(coverage[k] for k in ("bound_without_invoke_ids", "reference_without_ref_ids", "bound_reference_overlap_ids"))
        return {"schema_version": 1, "snapshot_sha256": measured, "snapshot_bytes": before[2], "status": "REVIEW" if issues else "CONSISTENT",
                "tables": counts, "record_identity_projection_sha256":projection_pin, "relations": relations, "coverage": coverage, "name_resolution": name_resolution, "execution_verified": False,
                "scope": "structural_snapshot_only",
                "numeric_lookup": numeric_lookup, "name_selector":name_selector,
                "catalog_schema": schema,
                "foreign_key_scope": {"declared_constraints": fk_constraints,
                                      "status": "checked" if fk_constraints else "none_declared"},
                # Read-only SQLite integrity_check does not certify arbitrary CHECK constraints.
                "sqlite_checks": {"integrity_check": "ok", "foreign_key_check": "ok",
                                  "check_constraints": "not_verified"}}
    except AuditRefusal:
        raise
    except (OSError, sqlite3.Error, ValueError, RuntimeError, AttributeError):
        raise AuditRefusal("snapshot unavailable, malformed, or audit budget exceeded") from None

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        report = audit(args.snapshot)
    except AuditRefusal as exc:
        print(json.dumps({"schema_version": 1, "status": "REFUSED", "reason": str(exc)}))
        return 4
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "CONSISTENT" else 3

if __name__ == "__main__":
    raise SystemExit(main())
