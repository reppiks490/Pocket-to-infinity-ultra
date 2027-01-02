"""Aggregate observed route metadata drift on explicit checkpointed copies.

The four optional fields are not interpreted as permission or an actual route.
Only per-field digests leave the reader, and no raw IDs/digests leave the
aggregate. Missing legacy columns remain explicitly unverified.
"""
from contextlib import closing
import hashlib
import sqlite3
import registry_audit as structure

FIELDS=("invoke_status","installed_path","entrypoint","blocker")
REFERENCE_FIELDS=("class","installed_status")
MAX_ROWS=100_000
MAX_HISTORY_ROWS=200_000
MAX_FIELD_BYTES=4096
MAX_TOTAL_BYTES=16*1024*1024
MAX_HISTORY_METADATA_BYTES=64*1024*1024

class MetadataWorkBudget:
    """Charge attempted typed field bytes across both readers, without refunds."""
    def __init__(self,limit):
        structure.require(type(limit) is int and limit>=0,"invalid metadata work budget")
        self.remaining=limit

    def consume(self,size):
        structure.require(size<=self.remaining,"aggregate metadata byte work budget exceeded")
        self.remaining-=size

def _unchanged(path,expected):
    try:
        structure.require(structure.snapshot(path)==expected,"snapshot changed across metadata read")
    except (OSError,RuntimeError):
        raise structure.AuditRefusal("snapshot changed across metadata read") from None

def read_route_metadata(path,expected,*,row_limit=None,work_budget=None):
    return _read_metadata(path,expected,reference=False,row_limit=row_limit,work_budget=work_budget)


def read_reference_metadata(path,expected,*,row_limit=None,work_budget=None):
    # These are stored strings only, never proof of installation or license.
    return _read_metadata(path,expected,reference=True,row_limit=row_limit,work_budget=work_budget)


def _row_cap(row_limit):
    structure.require(row_limit is None or (type(row_limit) is int and row_limit>=0),"invalid history metadata row budget")
    return min(MAX_ROWS,row_limit) if row_limit is not None else MAX_ROWS

def _aggregate_cap(row_limit,observed):
    if row_limit is not None:
        structure.require(observed<row_limit,"metadata history row budget exceeded")

def _read_metadata(path,expected,*,reference,row_limit=None,work_budget=None):
    cap=_row_cap(row_limit)
    structure.require(work_budget is None or type(work_budget) is MetadataWorkBudget,"invalid metadata work budget")
    # Fixed first-party identifiers; no SQL constructed from catalog data.
    table,fields,pragma = (("ref_install",REFERENCE_FIELDS,
        "PRAGMA main.table_xinfo(ref_install)")
        if reference else ("invoke_registry",FIELDS,
        "PRAGMA main.table_xinfo(invoke_registry)"))
    _unchanged(path,expected)
    try:
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA temp_store=MEMORY")
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,16*1024*1024)
            budget=iter(range(1000))
            db.set_progress_handler(lambda:next(budget,None) is None,50000)
            if db.execute("SELECT type FROM pragma_table_list WHERE schema='main' AND name=?",(table,)).fetchone()!=("table",):
                return "STRUCTURE_UNVERIFIED",None
            ordinary={r[1] for r in db.execute(pragma) if r[6]==0}
            if not {"idx",*fields}<=ordinary:
                return "MISSING_ORDINARY_FIELDS",None
            rows={};total=0
            # Refuse malformed or oversized stored values without copying
            # their bodies into Python. SQL BLOB lengths use the database
            # encoding: UTF-16 needs a conservative 2x bound to preserve
            # every valid UTF-8 scalar value at the exact public limit.
            # The original exact UTF-8 and per-field work checks remain.
            encoding=db.execute("PRAGMA encoding").fetchone()[0]
            if encoding not in ("UTF-8","UTF-16le","UTF-16be"):
                return "READ_REFUSED",None
            bound=MAX_FIELD_BYTES if encoding=="UTF-8" else 2*MAX_FIELD_BYTES
            projection=["CASE WHEN typeof(idx)='integer' THEN idx ELSE NULL END"]
            for field in fields:
                projection.append(f"CASE WHEN typeof({field})='null' THEN NULL "
                                  f"WHEN typeof({field})='text' AND length(CAST({field} AS BLOB))<=? "
                                  f"THEN {field} ELSE 0 END")
            # Identifiers are fixed first-party field constants only; the
            # integer sentinel follows the same invalid-metadata path.
            query="SELECT "+",".join(projection)+" FROM "+table+" LIMIT ?"
            for idx,*values in db.execute(query,(*[bound]*len(fields),cap+1)):
                _aggregate_cap(row_limit,len(rows))
                if type(idx) is not int or idx<0 or idx in rows or len(rows)>=cap:
                    return "INVALID_OR_BOUNDED_METADATA",None
                # The reviewed CLI rejects C0/C1/DEL in invoke status and
                # path labels. Stable malformed labels must not qualify as
                # observed compatible metadata. Blocker prose and entrypoint
                # syntax have separate contracts; this is not activation.
                if not reference and any(type(value) is str and
                        structure.IDENTITY_CONTROL.search(value) is not None
                        for value in values[:2]):
                    return "INVALID_OR_BOUNDED_METADATA",None
                digests=[]
                for value in values:
                    if value is None:data=b"\0"
                    elif type(value) is str and len(value)<=MAX_FIELD_BYTES:
                        data=b"\1"+value.encode("utf-8")
                        if len(data)-1>MAX_FIELD_BYTES:return "INVALID_OR_BOUNDED_METADATA",None
                    else:return "INVALID_OR_BOUNDED_METADATA",None
                    if work_budget is not None:work_budget.consume(len(data))
                    total+=len(data)
                    if total>MAX_TOTAL_BYTES:return "INVALID_OR_BOUNDED_METADATA",None
                    digests.append(hashlib.sha256(data).digest())
                rows[idx]=tuple(digests)
            return "OBSERVED",rows
    except structure.AuditRefusal:
        raise
    except (sqlite3.Error,UnicodeError,ValueError,OSError,RuntimeError):
        return "READ_REFUSED",None
    finally:
        _unchanged(path,expected)

def _validate_stages(stages,*,width=None):
    # Compare only the bounded stage shapes returned by the readers. An
    # inconsistent status/payload pair is not an observed zero or change.
    structure.require(type(stages) in (tuple,list) and 2<=len(stages)<=8,"invalid metadata stage count")
    invalid="INVALID_OR_BOUNDED_MEMBERSHIP" if width is None else "INVALID_OR_BOUNDED_METADATA"
    unavailable={"STRUCTURE_UNVERIFIED","MISSING_ORDINARY_FIELDS",invalid,"READ_REFUSED"}
    total_rows=0
    for stage in stages:
        structure.require(type(stage) in (list,tuple) and len(stage)==2,"invalid metadata stage")
        status,values=stage
        structure.require(type(status) is str and (status=="OBSERVED" or status in unavailable),"unknown metadata stage status")
        if status!="OBSERVED":
            structure.require(values is None,"unobserved metadata stage has payload")
            continue
        structure.require(type(values) is (set if width is None else dict) and len(values)<=MAX_ROWS,
                          "invalid observed metadata shape")
        total_rows+=len(values)
        structure.require(total_rows<=MAX_HISTORY_ROWS,"aggregate metadata history row budget exceeded")
        structure.require(all(type(idx) is int and idx>=0 for idx in values),"invalid observed storage identity")
        if width is not None:
            structure.require(all(type(v) is tuple and len(v)==width and
                                  all(type(x) is bytes and len(x)==32 for x in v) for v in values.values()),
                              "invalid observed metadata digest shape")


def compare_metadata(stages,*,fields=FIELDS,scope="four_explicit_stored_route_metadata_fields_only"):
    _validate_stages(stages,width=len(fields))
    field_ids={field:set() for field in fields}
    changed=set();added=set();removed=set();transitions=0
    for (_,a),(_,b) in zip(stages,stages[1:]):
        if a is None or b is None:continue
        new=b.keys()-a.keys();gone=a.keys()-b.keys()
        added.update(new);removed.update(gone)
        touched=False
        for idx in a.keys()&b.keys():
            if a[idx]!=b[idx]:
                touched=True;changed.add(idx)
                for field,x,y in zip(fields,a[idx],b[idx]):
                    if x!=y:field_ids[field].add(idx)
        transitions+=bool(new or gone or touched)
    # A verified route may disappear from a verified copy or be hidden by
    # an unverified stage. Compare consecutive observations of each ID
    # separately from the original adjacent-stage transition counters.
    last_seen={}
    last_verified_stage=-1
    gap_changed=set()
    gap_after_absence=set()
    gap_field_ids={field:set() for field in fields}
    same_reobserved=set();same_after_absence=set();same_across_unknown=set()
    same_observations=0
    gap_counts={category:{"same":0,"changed":0} for category in
                ("verified_absence_only","unverified_only","mixed")}
    unknown_stages=set()
    for stage,(_,rows) in enumerate(stages):
        if rows is None:
            unknown_stages.add(stage)
            continue
        for idx,values in rows.items():
            if idx in last_seen:
                previous_stage,previous_values=last_seen[idx]
                if previous_stage<stage-1:
                    # No intermediate stage can contain this ID, by construction.
                    # Classify each pair once; do not infer its hidden changes.
                    absent=previous_stage<last_verified_stage
                    unknown=any(previous_stage<i<stage for i in unknown_stages)
                    category="mixed" if absent and unknown else "verified_absence_only" if absent else "unverified_only"
                    gap_counts[category]["same" if previous_values==values else "changed"]+=1
                if previous_stage<stage-1 and previous_values!=values:
                    gap_changed.add(idx)
                    if previous_stage<last_verified_stage:
                        gap_after_absence.add(idx)
                    for field,x,y in zip(fields,previous_values,values):
                        if x!=y:gap_field_ids[field].add(idx)
                elif previous_stage<stage-1:
                    same_reobserved.add(idx);same_observations+=1
                    if previous_stage<last_verified_stage:same_after_absence.add(idx)
                    if any(previous_stage<i<stage for i in unknown_stages):same_across_unknown.add(idx)
            last_seen[idx]=(stage,values)
        last_verified_stage=stage
    # Consecutive verified route sets across unknown stages can prove an
    # observed membership difference, but not when (or how often) it occurred.
    gap_added=set();gap_removed=set();gap_membership_observations=0;gap_membership_unchanged=0
    previous_stage=-1;previous_rows=None
    for stage,(_,rows) in enumerate(stages):
        if rows is None:continue
        if previous_rows is not None and stage>previous_stage+1:
            new=rows.keys()-previous_rows.keys()
            gone=previous_rows.keys()-rows.keys()
            gap_added.update(new);gap_removed.update(gone)
            gap_membership_observations+=bool(new or gone)
            gap_membership_unchanged+=not (new or gone)
        previous_stage,previous_rows=stage,rows
    first,last=stages[0][1],stages[-1][1]
    membership_restored=sum((idx in first)==(idx in last) for idx in gap_added|gap_removed) if first is not None and last is not None else None
    gap_restored=sum(idx in first and idx in last and first[idx]==last[idx]
                     for idx in gap_changed) if first is not None and last is not None else None
    restored=sum(idx in first and idx in last and first[idx]==last[idx] for idx in changed) if first is not None and last is not None else None
    unverified=sum(rows is None for _,rows in stages)
    invalid=sum(status in ("INVALID_OR_BOUNDED_METADATA","READ_REFUSED") for status,_ in stages)
    return {"scope":scope,
            "status":"REVIEW" if transitions or gap_changed or gap_membership_observations else "UNVERIFIED" if unverified else "OBSERVED_METADATA_UNCHANGED",
            "stage_statuses":[status for status,_ in stages],
            "endpoint_observation_status":"OBSERVED" if first is not None and last is not None else "UNVERIFIED",
            "unverified_stages":unverified,"invalid_or_refused_stages":invalid,
            "changed_observed_transitions":transitions,"changed_distinct_ids":len(changed),
            "added_route_ids":len(added),"removed_route_ids":len(removed),
            "field_changed_ids":{field:len(field_ids[field]) for field in fields},
            "endpoint_restored_after_change_ids":restored,"counts_may_overlap":True,
            "nonadjacent_metadata":{
                "scope":"consecutive_observations_of_id_across_one_or_more_intervening_stages",
                "changed_distinct_ids":len(gap_changed),
                "after_verified_absence_changed_ids":len(gap_after_absence),
                "same_value_reobserved_ids":len(same_reobserved),
                "same_value_reobservations":same_observations,
                "gap_observation_counts":gap_counts,
                "after_verified_absence_same_value_ids":len(same_after_absence),
                "across_unverified_same_value_ids":len(same_across_unknown),
                "field_changed_ids":{field:len(gap_field_ids[field]) for field in fields},
                "endpoint_restored_after_change_ids":gap_restored,
                "counts_may_overlap":True,"intervening_values_inferred":False},
            "nonadjacent_route_membership":{
                "scope":"consecutive_verified_route_sets_across_unverified_stages",
                "changed_observations":gap_membership_observations,
                "unchanged_observations":gap_membership_unchanged,
                "added_route_ids":len(gap_added),"removed_route_ids":len(gap_removed),
                "endpoint_restored_membership_ids":membership_restored,
                "counts_may_overlap":True,"intervening_membership_inferred":False},
            "execution_authorized":False,"chronology_authenticated":False}


def read_reference_membership(path,expected,*,row_limit=None):
    """Observe exact ordinary ref_install IDs, not installation state."""
    cap=_row_cap(row_limit)
    _unchanged(path,expected)
    try:
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA temp_store=MEMORY")
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,16*1024*1024)
            budget=iter(range(1000))
            db.set_progress_handler(lambda:next(budget,None) is None,50000)
            if db.execute("SELECT type FROM pragma_table_list WHERE schema='main' AND name='ref_install'").fetchone()!=("table",):
                return "STRUCTURE_UNVERIFIED",None
            ordinary={r[1] for r in db.execute("PRAGMA main.table_xinfo(ref_install)") if r[6]==0}
            if "idx" not in ordinary:return "MISSING_ORDINARY_FIELDS",None
            ids=set()
            for (idx,) in db.execute("SELECT CASE WHEN typeof(idx)='integer' THEN idx ELSE NULL END FROM ref_install LIMIT ?",(cap+1,)):
                _aggregate_cap(row_limit,len(ids))
                if type(idx) is not int or idx<0 or idx in ids or len(ids)>=cap:
                    return "INVALID_OR_BOUNDED_MEMBERSHIP",None
                ids.add(idx)
            return "OBSERVED",ids
    except structure.AuditRefusal:
        raise
    except (sqlite3.Error,ValueError,UnicodeError,OSError,RuntimeError):
        return "READ_REFUSED",None
    finally:
        _unchanged(path,expected)


def compare_reference_membership(stages):
    _validate_stages(stages)
    # Count transitions separately across unverified gaps; never infer
    # membership during an unknown stage or interpret rows as installed.
    added=set();removed=set();gap_added=set();gap_removed=set()
    adjacent=nonadjacent=unchanged_nonadjacent=0;previous=None;previous_stage=-1
    for stage,(_,ids) in enumerate(stages):
        if ids is None:continue
        if previous is not None:
            new=ids-previous;gone=previous-ids
            if stage==previous_stage+1:
                adjacent+=bool(new or gone);added.update(new);removed.update(gone)
            else:
                nonadjacent+=bool(new or gone);gap_added.update(new);gap_removed.update(gone)
                unchanged_nonadjacent+=not(new or gone)
        previous=ids;previous_stage=stage
    first,last=stages[0][1],stages[-1][1]
    touched=added|removed|gap_added|gap_removed
    restored=sum((idx in first)==(idx in last) for idx in touched) if first is not None and last is not None else None
    unknown=sum(ids is None for _,ids in stages)
    invalid=sum(status in ("INVALID_OR_BOUNDED_MEMBERSHIP","READ_REFUSED") for status,_ in stages)
    return {"scope":"ordinary_stored_ref_install_membership_only",
            "status":"REVIEW" if adjacent or nonadjacent else "UNVERIFIED" if unknown else "OBSERVED_MEMBERSHIP_UNCHANGED",
            "stage_statuses":[status for status,_ in stages],
            "endpoint_observation_status":"OBSERVED" if first is not None and last is not None else "UNVERIFIED",
            "unverified_stages":unknown,"invalid_or_refused_stages":invalid,
            "changed_adjacent_observations":adjacent,"changed_nonadjacent_observations":nonadjacent,
            "unchanged_nonadjacent_observations":unchanged_nonadjacent,
            "added_distinct_ids":len(added),"removed_distinct_ids":len(removed),
            "nonadjacent_added_distinct_ids":len(gap_added),"nonadjacent_removed_distinct_ids":len(gap_removed),
            "endpoint_restored_membership_ids":restored,"counts_may_overlap":True,
            "intervening_membership_inferred":False,"chronology_authenticated":False,
            "installation_verified":False,"execution_authorized":False}



def compare_reference_metadata(stages):
    result=compare_metadata(stages,fields=REFERENCE_FIELDS,scope="two_explicit_stored_reference_metadata_fields_only")
    result["installation_verified"]=False
    return result
