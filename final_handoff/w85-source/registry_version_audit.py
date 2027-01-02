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
from registry_audit import AuditRefusal, require, snapshot, digest_snapshot, valid_identity, id_set_digest, identity_projection_digest

MAX_RECORDS = 100_000
MAX_IDENTITY_BYTES = 4096
MAX_TOTAL_IDENTITY_BYTES = 16 * 1024 * 1024
MAX_HISTORY_IDENTITY_BYTES = 64 * 1024 * 1024

class IdentityWorkBudget:
    def __init__(self):
        self.remaining=MAX_HISTORY_IDENTITY_BYTES

    def consume(self,size):
        require(size<=self.remaining,"history identity byte budget exceeded")
        self.remaining-=size


def read_copy(filename,*,record_limit=None,identity_budget=None,expected_snapshot=None):
    if record_limit is None:record_limit=MAX_RECORDS
    require(type(record_limit) is int and 0<=record_limit<=MAX_RECORDS,"invalid record budget")
    require(identity_budget is None or type(identity_budget) is IdentityWorkBudget,"invalid identity work budget")
    path = Path(filename).absolute()
    try:
        before = snapshot(path)
        require(expected_snapshot is None or before==expected_snapshot, "snapshot changed before comparison read")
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
            encoding=db.execute("PRAGMA encoding").fetchone()[0]
            max_storage=MAX_IDENTITY_BYTES if encoding=="UTF-8" else 2*MAX_IDENTITY_BYTES
            query=("SELECT CASE WHEN typeof(idx)='integer' THEN idx ELSE NULL END,"
                   "CASE WHEN typeof(kind)='text' AND length(CAST(kind AS BLOB))<=? THEN kind ELSE NULL END,"
                   "CASE WHEN typeof(name)='text' AND length(CAST(name AS BLOB))<=? THEN name ELSE NULL END "
                   "FROM records LIMIT ?")
            for idx,kind,name in db.execute(query,(max_storage,max_storage,record_limit+1)):
                require(len(identities) < record_limit, "record budget exceeded")
                require(type(idx) is int and idx>=0 and idx not in identities,
                        "invalid or duplicate stored record ID")
                require(valid_identity(kind) and valid_identity(name), "malformed stored identity")
                require(len(kind)+len(name)<=MAX_IDENTITY_BYTES, "identity byte budget exceeded")
                encoded_size=len(kind.encode("utf-8"))+len(name.encode("utf-8"))
                require(encoded_size<=MAX_IDENTITY_BYTES, "identity byte budget exceeded")
                if identity_budget is not None:identity_budget.consume(encoded_size)
                size+=encoded_size
                require(size<=MAX_TOTAL_IDENTITY_BYTES, "total identity byte budget exceeded")
                identity=(kind,name)
                identities[idx]=identity
                by_identity[identity].append(idx)
        digest=digest_snapshot(path,before)
        require(snapshot(path)==before,"snapshot changed during comparison read")
        return {"sha256":digest,"bytes":before[2],"records":len(identities),"id_set_sha256":id_set_digest(identities),"identity_projection_sha256":identity_projection_digest((idx,*identities[idx]) for idx in sorted(identities))},identities,by_identity,before,path
    except AuditRefusal:
        raise
    except (OSError,sqlite3.Error,ValueError,RuntimeError,AttributeError):
        raise AuditRefusal("snapshot unavailable, malformed, or comparison budget exceeded") from None


def _preflight(files):
    # Stat-only admission of the entire supplied set, before any digest/SQL.
    # This is not a stable filesystem snapshot; subsequent reads rebind it.
    states=[];physical=set();total=0
    for filename in files:
        try:
            path=Path(filename).absolute();expected=snapshot(path)
        except (OSError,ValueError,TypeError,RuntimeError):
            raise AuditRefusal("history snapshot unavailable or malformed") from None
        require(expected[:2] not in physical,"history requires distinct physical copies")
        physical.add(expected[:2]);total+=expected[2]
        require(total<=MAX_HISTORY_BYTES,"history byte budget exceeded")
        states.append((path,expected))
    return states


def move_topology(edges):
    """Classify disjoint directed unique-label moves; never publish mappings."""
    require(type(edges) is dict and len(edges)<=MAX_RECORDS and
            all(type(a) is int and type(b) is int and a>=0 and b>=0 and a!=b
                for a,b in edges.items()) and len(set(edges.values()))==len(edges),
            "invalid unique identity move graph")
    unseen=set(edges)
    chain_moves=cycle_moves=chain_components=cycle_components=0
    max_chain=max_cycle=0
    for start in edges.keys()-set(edges.values()):
        length=0;node=start
        while node in unseen:
            unseen.remove(node);length+=1;node=edges[node]
        chain_components+=1;chain_moves+=length;max_chain=max(max_chain,length)
    # With indegree and outdegree at most one, remaining components are cycles.
    while unseen:
        start=next(iter(unseen));node=start;length=0
        while node in unseen:
            unseen.remove(node);length+=1;node=edges[node]
        require(node==start and length>=2,"invalid cycle topology")
        cycle_components+=1;cycle_moves+=length;max_cycle=max(max_cycle,length)
    require(chain_moves+cycle_moves==len(edges),"move partition mismatch")
    return {"scope":"unique_adjacent_label_moves_only","move_observations":len(edges),
            "cycle_components":cycle_components,"cycle_moves":cycle_moves,"max_cycle_moves":max_cycle,
            "chain_components":chain_components,"chain_moves":chain_moves,"max_chain_moves":max_chain,
            "automatic_remap_authorized":False,"identity_authenticated":False}


def move_slot_occupancy(edges, before, after):
    """Partition unique observed moves by numeric slot occupancy only.

    Source occupied afterwards does not identify its new occupant; destination
    occupied before does not imply overwrite, execution or a migration order.
    """
    require(all(a in before and b in after for a,b in edges.items()),"move slot observation mismatch")
    counts={"source_vacated_destination_new":0,"source_vacated_destination_preexisting":0,
            "source_occupied_destination_new":0,"source_occupied_destination_preexisting":0}
    for a,b in edges.items():
        key=("source_occupied" if a in after else "source_vacated")+("_destination_preexisting" if b in before else "_destination_new")
        counts[key]+=1
    return {"scope":"unique_adjacent_move_numeric_slot_occupancy_only","move_observations":len(edges),
            "partition":counts,"migration_order_inferred":False,"automatic_remap_authorized":False}


def compare(before_file,after_file):
    initial=_preflight((before_file,after_file))
    budget=IdentityWorkBudget()
    before,old,old_names,old_stat,old_path=read_copy(before_file,identity_budget=budget,expected_snapshot=initial[0][1])
    after,new,new_names,new_stat,new_path=read_copy(after_file,identity_budget=budget,expected_snapshot=initial[1][1])
    # As with the history API, two observations must identify distinct
    # physical copies; byte-identical independently stored copies are valid.
    require(old_stat[:2]!=new_stat[:2],"comparison requires distinct physical copies")
    require((old_path,old_stat)==initial[0] and (new_path,new_stat)==initial[1],"snapshot changed after preflight")
    shared=old.keys()&new.keys()
    stable=sum(old[idx]==new[idx] for idx in shared)
    reassigned=len(shared)-stable
    shared_names=old_names.keys()&new_names.keys()
    edges={old_names[key][0]:new_names[key][0] for key in shared_names
           if len(old_names[key])==len(new_names[key])==1 and old_names[key][0]!=new_names[key][0]}
    moves=len(edges)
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
    return {"schema_version":1,"before":before,"after":after,"counts":counts,"identity_move_topology":move_topology(edges),"identity_move_slot_occupancy":move_slot_occupancy(edges,old,new),
            "status":"REVIEW" if review else "PREVIOUS_NUMERIC_BINDINGS_PRESERVED",
            "scope":"stored_record_identity_only","counts_may_overlap":True,
            "cross_snapshot_invocation_authorized":False}


MAX_HISTORY_SNAPSHOTS = 8
MAX_HISTORY_RECORDS = 200_000
MAX_HISTORY_BYTES = 1024 * 1024 * 1024


def slot_lifecycle(presence, changed, stages, occurrences, reappeared):
    """Disjoint observed storage-slot lifecycle; no chronology or mapping claim."""
    counts={key:0 for key in ("all_stages","retired","introduced_retained","transient","gapped")}
    changed_counts=dict.fromkeys(counts,0)
    observed=0;mask_all=(1<<stages)-1
    for idx,mask in presence.items():
        require(0<mask<=mask_all,"invalid slot presence mask")
        observed+=mask.bit_count()
        lowest=(mask&-mask).bit_length()-1
        highest=mask.bit_length()-1
        if mask.bit_count()!=highest-lowest+1:key="gapped"
        elif lowest==0 and highest==stages-1:key="all_stages"
        elif lowest==0:key="retired"
        elif highest==stages-1:key="introduced_retained"
        else:key="transient"
        counts[key]+=1;changed_counts[key]+=idx in changed
    require(observed==occurrences and sum(counts.values())==len(presence) and
            sum(changed_counts.values())==len(changed) and counts["gapped"]==len(reappeared),
            "slot lifecycle reconciliation failed")
    return {"scope":"numeric_slots_in_supplied_observations_only","stage_count":stages,
            "distinct_observed_ids":len(presence),"observed_record_occurrences":observed,
            "partition":counts,"changed_identity_partition":changed_counts,
            "counts_disjoint_within_each_partition":True,"chronology_authenticated":False,
            "automatic_remap_authorized":False}


NAME_RESOLUTION_CLASSES=("absent","unique","ambiguous_same_kind","ambiguous_cross_kind")


def name_resolution_states(by_identity):
    """Exact stored name-only evidence; no normalization or route authority.

    Track the sole observed (ID, kind) only for unique names; ambiguity must
    not be collapsed into an arbitrary representative.
    """
    grouped={}
    for (kind,name),ids in by_identity.items():
        count,prior_kind,sole=grouped.get(name,(0,kind,None))
        grouped[name]=(count+len(ids),kind if prior_kind==kind else None,
                       (ids[0],kind) if count==0 and len(ids)==1 else None)
    return {name:("unique" if count==1 else "ambiguous_cross_kind" if kind is None else "ambiguous_same_kind",sole)
            for name,(count,kind,sole) in grouped.items()}


NAME_CONFLICT_CLASSES=("unique","same_kind_only","cross_kind_only","mixed","absent")

def _name_conflict_observation(by_identity):
    grouped={}
    for (kind,name),ids in by_identity.items():
        n=len(ids)
        rows,kinds,same=grouped.get(name,(0,0,0))
        grouped[name]=(rows+n,kinds+1,same+n*(n-1)//2)
    partition=dict.fromkeys(NAME_CONFLICT_CLASSES[:-1],0)
    states={};same_pairs=cross_pairs=ambiguous_rows=0
    for name,(rows,kinds,same) in grouped.items():
        cross=rows*(rows-1)//2-same
        if rows==1:state="unique"
        elif same and cross:state="mixed"
        elif same:state="same_kind_only"
        else:state="cross_kind_only"
        states[name]=state;partition[state]+=1
        same_pairs+=same;cross_pairs+=cross
        if rows>1:ambiguous_rows+=rows
    return {"scope":"exact_stored_name_collision_topology_only","partition":partition,
            "same_kind_pairs":same_pairs,"cross_kind_pairs":cross_pairs,
            "ambiguous_row_occurrences":ambiguous_rows,"route_authority_verified":False},states


def name_conflict_topology(by_identity):
    return _name_conflict_observation(by_identity)[0]


def name_conflict_transition(before,after):
    matrix={a:dict.fromkeys(NAME_CONFLICT_CLASSES,0) for a in NAME_CONFLICT_CLASSES}
    for label in before.keys()|after.keys():
        matrix[before.get(label,"absent")][after.get(label,"absent")]+=1
    return {"matrix":matrix,"intervening_state_inferred":False}


def name_resolution_transition(before,after):
    matrix={a:dict.fromkeys(NAME_RESOLUTION_CLASSES,0) for a in NAME_RESOLUTION_CLASSES}
    partition=dict.fromkeys(("same_id_same_kind","same_id_changed_kind",
                            "changed_id_same_kind","changed_id_changed_kind"),0)
    distinct=before.keys()|after.keys()
    for name in distinct:
        a,at=before.get(name,("absent",None));b,bt=after.get(name,("absent",None))
        matrix[a][b]+=1
        if a==b=="unique":
            require(at is not None and bt is not None,"unique name target missing")
            key=("same_id" if at[0]==bt[0] else "changed_id")+("_same_kind" if at[1]==bt[1] else "_changed_kind")
            partition[key]+=1
    require(sum(sum(row.values())for row in matrix.values())==len(distinct),"name transition partition mismatch")
    require(sum(partition.values())==matrix["unique"]["unique"],"unique name target partition mismatch")
    return {"distinct_names_in_either_stage":len(distinct),"matrix":matrix,
            "unique_name_target_partition":partition}


DECIMAL_SELECTOR_CLASSES=("absent","literal","decimal_rejected","numeric_same_id",
                          "numeric_other_missing","numeric_other_existing")


def decimal_selector_observation(records,idx):
    if idx not in records:return "absent",None
    name=records[idx][1]
    if not name.isdecimal():return "literal",None
    if not name.isascii() or len(name)>18:return "decimal_rejected",None
    target=int(name)
    if target==idx:return "numeric_same_id",target
    return ("numeric_other_existing" if target in records else "numeric_other_missing"),target


def numeric_selector_topology(records):
    """Aggregate CLI decimal grammar claim groups, not invocation bindings.

    Distinct stored spellings can denote one numeric slot even if every
    stored name is individually unique. A kind comparison is label evidence
    only; a target slot need not have executable route metadata.
    """
    groups=defaultdict(list)
    rejected=same=other_same=other_different=missing=0
    for idx,(kind,name) in records.items():
        category,target=decimal_selector_observation(records,idx)
        if category=="decimal_rejected":rejected+=1;continue
        if category=="literal":continue
        groups[target].append((idx,kind,name))
        if category=="numeric_same_id":same+=1
        elif category=="numeric_other_missing":missing+=1
        elif records[target][0]==kind:other_same+=1
        else:other_different+=1
    multi=[(target,group)for target,group in groups.items() if len(group)>1]
    count=sum(map(len,groups.values()))
    require(count==same+other_same+other_different+missing,"decimal claims partition mismatch")
    return {"scope":"decimal_selector_grammar_target_claim_groups_only",
            "accepted_decimal_source_rows":count,"rejected_decimal_source_rows":rejected,
            "target_groups":len(groups),"missing_target_groups":sum(t not in records for t in groups),
            "multiple_source_target_groups":len(multi),
            "multiple_source_missing_target_groups":sum(t not in records for t,_ in multi),
            "source_rows_in_multiple_claim_groups":sum(len(g)for _,g in multi),
            "mixed_kind_multiple_claim_groups":sum(len({kind for _,kind,_ in g})>1 for _,g in multi),
            "max_distinct_spellings":max((len({name for _,_,name in g})for g in groups.values()),default=0),
            "same_slot_claim_rows":same,"other_slot_same_kind_rows":other_same,
            "other_slot_different_kind_rows":other_different,"missing_target_claim_rows":missing,
            "target_execution_verified":False,"automatic_remap_authorized":False}


def decimal_selector_transition(before,after):
    """Only numeric-looking source slots observed in either stage.

    A target is a stored record slot, not a verified invocation. Stable
    spelling can begin referring to another slot or see its identity change.
    """
    ids={idx for idx,(_,name) in before.items() if name.isdecimal()}
    ids.update(idx for idx,(_,name) in after.items() if name.isdecimal())
    matrix={a:dict.fromkeys(DECIMAL_SELECTOR_CLASSES,0) for a in DECIMAL_SELECTOR_CLASSES}
    changed=0
    for idx in ids:
        a,at=decimal_selector_observation(before,idx);b,bt=decimal_selector_observation(after,idx)
        matrix[a][b]+=1
        if (a==b=="numeric_other_existing" and at==bt and
                before[idx][1]==after[idx][1] and before[at]!=after[bt]):
            changed+=1
    require(sum(sum(v.values()) for v in matrix.values())==len(ids),"decimal selector transition mismatch")
    return {"distinct_source_ids":len(ids),"matrix":matrix,
            "stable_name_other_target_identity_changes":changed}


def name_ambiguity_lifecycle(same,cross,terminal,stage_count):
    labels={k for k in same.keys()|cross.keys() if same.get(k,0)|cross.get(k,0)}
    masks={k:same.get(k,0)|cross.get(k,0) for k in labels}
    episodes={k:(mask & ~(mask<<1)).bit_count() for k,mask in masks.items()}
    terminal_counts={"ambiguous":0,"unique":0,"absent":0}
    for k in labels:
        state=terminal.get(k,("absent",None))[0]
        terminal_counts["ambiguous" if state.startswith("ambiguous") else state]+=1
    return {"scope":"observed_name_ambiguity_only","distinct_ever_ambiguous":len(labels),
            "same_kind_name_stage_observations":sum(same.get(k,0).bit_count() for k in labels),
            "cross_kind_name_stage_observations":sum(cross.get(k,0).bit_count() for k in labels),
            "distinct_ever_both_categories":sum(bool(same.get(k,0) and cross.get(k,0)) for k in labels),
            "observed_ambiguity_episodes":sum(episodes.values()),
            "names_with_recurrent_ambiguity":sum(v>1 for v in episodes.values()),
            "names_ambiguous_at_every_observation":sum(mask==(1<<stage_count)-1 for mask in masks.values()),
            "terminal_partition":terminal_counts,"between_observations_inferred":False,
            "automatic_remap_authorized":False}


def compare_history(files):
    """Compare the supplied order, not an authenticated history.

    A clean endpoints-only comparison cannot see intermediate disappearances
    or reassignments. Bind every observed stage, count distinct affected IDs,
    and never infer continuous authority or unobserved events.
    """
    require(type(files) in (tuple,list) and 2 <= len(files) <= MAX_HISTORY_SNAPSHOTS,
            "history requires two to eight explicitly ordered copies")
    initial=_preflight(files)
    checks = []
    receipts = []
    physical = set()
    first = {}
    last = {}
    previous = {}
    reappeared = set()
    presence = {}
    reused = set()
    reassigned = set()
    changed = set()
    removed = set()
    # Compare unique identity observations separately from storage ID churn.
    first_unique = {}
    last_unique = {}
    ambiguous_stages = {}
    moved_unique = set()
    gap_changed = set()
    gap_absent = set()
    gap_ambiguous = set()
    gap_same = set()
    gap_same_absent = set()
    gap_same_ambiguous = set()
    gap_same_observations = 0
    adjacent_moves = 0
    moves_per_identity=defaultdict(int)
    previous_moves={}
    consecutive_pairs=immediate_reversals=0
    topologies=[]
    slot_occupancy=[]
    name_transitions=[];previous_name_states={}
    conflict_stages=[];conflict_transitions=[];previous_conflict_states={}
    last_unique_name={};name_ambiguous_mask={};name_same_kind_mask={};name_cross_kind_mask={}
    name_gap_partition={g:dict.fromkeys(("same_id_same_kind","same_id_changed_kind",
                         "changed_id_same_kind","changed_id_changed_kind"),0)
                        for g in ("absence_only","ambiguity_only","mixed")}
    decimal_transitions=[];decimal_claim_stages=[]
    ambiguous_snapshots = 0
    empty_snapshots = 0
    total_records = 0
    total_bytes = 0
    identity_budget=IdentityWorkBudget()
    for stage,(path,expected) in enumerate(initial):
        try:
            require(snapshot(path)==expected,"snapshot changed after preflight")
        except (OSError,ValueError,TypeError,RuntimeError):
            raise AuditRefusal("history snapshot unavailable or changed") from None
        require(expected[:2] not in physical, "history requires distinct physical copies")
        require(total_bytes + expected[2] <= MAX_HISTORY_BYTES, "history byte budget exceeded")
        receipt,current,names,observed,path = read_copy(path,record_limit=min(MAX_RECORDS,MAX_HISTORY_RECORDS-total_records),identity_budget=identity_budget,expected_snapshot=expected)
        require(observed == expected, "history snapshot changed before read")
        total_bytes += receipt["bytes"]
        total_records += receipt["records"]
        require(total_records <= MAX_HISTORY_RECORDS, "history record budget exceeded")
        physical.add(observed[:2])
        receipts.append(receipt)
        checks.append((path,observed))
        ambiguous_snapshots += any(len(ids)>1 for ids in names.values())
        empty_snapshots += not current
        edges={}
        current_moves={}
        for identity, ids in names.items():
            if len(ids)!=1:
                ambiguous_stages.setdefault(identity,set()).add(stage)
                continue
            idx=ids[0]
            if stage==0:first_unique[identity]=idx
            if identity in last_unique:
                prior,prior_idx=last_unique[identity]
                if idx!=prior_idx:
                    if prior==stage-1:
                        moved_unique.add(identity)
                        adjacent_moves+=1
                        edges[prior_idx]=idx
                        moves_per_identity[identity]+=1
                        current_moves[identity]=(prior_idx,idx)
                        if identity in previous_moves:
                            consecutive_pairs+=1
                            immediate_reversals+=previous_moves[identity][0]==idx
                    else:
                        gap_changed.add(identity)
                        ambiguous=sum(prior<i<stage for i in ambiguous_stages.get(identity,()))
                        if ambiguous:gap_ambiguous.add(identity)
                        if ambiguous<stage-prior-1:gap_absent.add(identity)
                elif prior<stage-1:
                    gap_same.add(identity)
                    gap_same_observations+=1
                    ambiguous=sum(prior<i<stage for i in ambiguous_stages.get(identity,()))
                    if ambiguous:gap_same_ambiguous.add(identity)
                    if ambiguous<stage-prior-1:gap_same_absent.add(identity)
            last_unique[identity]=(stage,idx)
        decimal_claim_stages.append(numeric_selector_topology(current))
        current_name_states=name_resolution_states(names)
        conflict_stage,conflict_states=_name_conflict_observation(names)
        conflict_stages.append(conflict_stage)
        if stage:conflict_transitions.append(name_conflict_transition(previous_conflict_states,conflict_states))
        previous_conflict_states=conflict_states
        # Recovered unique names can change targets after gaps even when
        # each endpoint has unique cardinality. Count observed episodes,
        # not an inferred trajectory, with absence/ambiguity kept separate.
        for label,(state,target) in current_name_states.items():
            if state!="unique":
                name_ambiguous_mask[label]=name_ambiguous_mask.get(label,0)|(1<<stage)
                category_mask=name_same_kind_mask if state=="ambiguous_same_kind" else name_cross_kind_mask
                category_mask[label]=category_mask.get(label,0)|(1<<stage)
                continue
            prior=last_unique_name.get(label)
            if prior is not None:
                previous_stage,old_target=prior
                if stage>previous_stage+1:
                    gap_mask=((1<<stage)-1)^((1<<(previous_stage+1))-1)
                    ambiguous=(name_ambiguous_mask.get(label,0)&gap_mask).bit_count()
                    absent=stage-previous_stage-1-ambiguous
                    g="mixed" if absent and ambiguous else "absence_only" if absent else "ambiguity_only"
                    k=("same_id" if old_target[0]==target[0] else "changed_id")+("_same_kind" if old_target[1]==target[1] else "_changed_kind")
                    name_gap_partition[g][k]+=1
            last_unique_name[label]=(stage,target)

        if stage:
            name_transitions.append(name_resolution_transition(previous_name_states,current_name_states))
            decimal_transitions.append(decimal_selector_transition(previous,current))
            topologies.append(move_topology(edges))
            slot_occupancy.append(move_slot_occupancy(edges,previous,current))
        previous_name_states=current_name_states
        previous_moves=current_moves
        if stage == 0:
            first = current.copy()
        else:
            removed.update(previous.keys()-current.keys())
        for idx,identity in current.items():
            presence[idx]=presence.get(idx,0)|(1<<stage)
            if idx in last:
                if idx not in previous:
                    reappeared.add(idx)
                    if last[idx] != identity:
                        reused.add(idx)
                elif previous[idx] != identity:
                    reassigned.add(idx)
                if last[idx] != identity:
                    changed.add(idx)
            last[idx] = identity
        previous = current
    try:
        require(all(snapshot(path)==expected for path,expected in checks),
                "snapshot changed across history comparison")
    except (OSError,RuntimeError):
        raise AuditRefusal("snapshot changed across history comparison") from None
    restored = sum(idx in previous and previous[idx]==first[idx] for idx in changed if idx in first)
    counts = {"reappeared_ids":len(reappeared),
              "reappeared_with_changed_identity_ids":len(reused),
              "adjacent_reassigned_ids":len(reassigned),
              "removed_at_any_observed_transition_ids":len(removed),
              "endpoint_restored_after_change_ids":restored,
              "ambiguous_snapshots":ambiguous_snapshots,
              "empty_snapshots":empty_snapshots}
    endpoint_restored=sum(identity in first_unique and identity in names and
                          len(names[identity])==1 and names[identity][0]==first_unique[identity]
                          for identity in moved_unique|gap_changed)
    identity_crosswalk={"scope":"unique_identity_observations_in_supplied_order_only",
                        "adjacent_moved_unique_identities":len(moved_unique),
                        "adjacent_move_observations":adjacent_moves,
                        "gap_changed_unique_identities":len(gap_changed),
                        "gap_after_absence_changed_identities":len(gap_absent),
                        "gap_after_ambiguity_changed_identities":len(gap_ambiguous),
                        "gap_same_id_unique_identities":len(gap_same),
                        "gap_same_id_observations":gap_same_observations,
                        "gap_after_absence_same_id_identities":len(gap_same_absent),
                        "gap_after_ambiguity_same_id_identities":len(gap_same_ambiguous),
                        "endpoint_restored_unique_identities":endpoint_restored,
                        "counts_may_overlap":True,"intervening_bindings_inferred":False}
    motion={"scope":"consecutive_unique_adjacent_moves_only",
            "identities_with_repeated_moves":sum(n>1 for n in moves_per_identity.values()),
            "max_moves_per_identity":max(moves_per_identity.values(),default=0),
            "consecutive_move_pairs":consecutive_pairs,
            "immediate_reversal_pairs":immediate_reversals,
            "nonreturn_move_pairs":consecutive_pairs-immediate_reversals,
            "intervening_motion_inferred":False}
    review = bool(removed or changed or ambiguous_snapshots or empty_snapshots)
    return {"schema_version":1,"snapshots":receipts,"counts":counts,"identity_crosswalk":identity_crosswalk,
            "adjacent_identity_move_topology":topologies,"adjacent_identity_motion":motion,
            "adjacent_identity_move_slot_occupancy":slot_occupancy,
            "observed_slot_lifecycle":slot_lifecycle(presence,changed,len(initial),total_records,reappeared),
            "observed_name_resolution_history":{"scope":"exact_name_only_adjacent_observations_not_numeric_binding_or_route_authority",
                "adjacent_transitions":name_transitions,
                "ambiguity_lifecycle":name_ambiguity_lifecycle(name_same_kind_mask,name_cross_kind_mask,previous_name_states,len(initial)),
                "conflict_topology":{"scope":"observed_exact_name_collision_topology_only",
                    "stages":conflict_stages,"adjacent_transitions":conflict_transitions,
                    "route_authority_verified":False,"chronology_authenticated":False},
                "nonadjacent_unique_name_observations":{"scope":"successive_unique_endpoints_separated_by_observed_absence_or_ambiguity",
                    "gap_observations":sum(sum(row.values())for row in name_gap_partition.values()),
                    "partition":name_gap_partition,"intervening_bindings_inferred":False},
                "automatic_remap_authorized":False,"chronology_authenticated":False},
            "observed_decimal_selector_history":{"scope":"stored_record_slots_only_no_route_or_invocation_authentication",
                "adjacent_transitions":decimal_transitions,"claim_topology_stages":decimal_claim_stages,
                "target_execution_verified":False,"automatic_remap_authorized":False},
            "status":"REVIEW" if review else "OBSERVED_BINDINGS_CONTINUOUS",
            "scope":"stored_record_identity_in_supplied_order_only",
            "counts_may_overlap":True,"chronology_authenticated":False,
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
