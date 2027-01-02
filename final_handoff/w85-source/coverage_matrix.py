"""Aggregate confidence evidence for supplied synthetic rows or owner claims.

Receipt groups identify repeated evidence labels, not independent execution.
Never consume the real catalog here. Count reconciliation is not promotion.
"""
from collections import Counter
import hashlib
import json
import re

STATES=("synthetic_task_label","startup_label","bound_declaration","host_declaration",
        "public_api_declaration","missing_evidence","blocked","reference")
MAX_ROWS=10000
MAX_AGGREGATE_ROWS=2**53-1
MAX_TEXT_BYTES=4096
MAX_TOTAL_TEXT_BYTES=4*1024*1024
HASH=re.compile(r"[0-9a-f]{64}\Z")
COMMIT=re.compile(r"[0-9a-f]{40}\Z")

def _require(ok,reason):
    if not ok:raise ValueError(reason)

def _bind(source):
    _require(type(source) is str and COMMIT.fullmatch(source) is not None,"source commit claim required")

def _digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")).hexdigest()

def _checked_text(x):
    _require(type(x) is str and 0<len(x)<=MAX_TEXT_BYTES and x.strip(),"bounded text required")
    try:b=x.encode("utf-8")
    except UnicodeError:raise ValueError("invalid Unicode") from None
    _require(len(b)<=MAX_TEXT_BYTES and not any(ord(c)<32 or 127<=ord(c)<=159 for c in x),"bounded text required")
    return len(b)

def _rows(rows):
    _require(type(rows) in (tuple,list) and len(rows)<=MAX_ROWS,"bounded synthetic rows required")
    checked={}
    size=0
    for row in rows:
        _require(type(row) is dict and len(row)==5 and all(type(key) is str and key in {"id","name","kind","state","receipt_group"} for key in row),"synthetic row shape invalid")
        idx=row["id"]
        _require(type(idx) is int and 0<=idx<10**18 and idx not in checked,"invalid or duplicate ID")
        size+=_checked_text(row["name"])+_checked_text(row["kind"])
        _require(size<=MAX_TOTAL_TEXT_BYTES,"synthetic text budget exceeded")
        state,group=row["state"],row["receipt_group"]
        _require(type(state) is str and state in STATES,"unknown evidence state")
        _require(group is None or (type(group) is str and HASH.fullmatch(group) is not None),"invalid receipt group label")
        checked[idx]=dict(row)
    return checked

def _base(status,source,total):
    return {"status":status,"source_commit_claim":source,"rows":total,"denominator":"rows",
            "independent_execution_verified":None,"promotion_authorized":False,
            "invocation_authorized":False}

def report(rows,source_commit):
    _bind(source_commit)
    checked=_rows(rows)
    return _report(checked,source_commit)

def _bipartite_cut_counts(identities,groups):
    """Count edge and vertex cuts iteratively, without publishing labels."""
    def neighbors(node):
        tag,value=node
        if tag==0:return iter((1,g) for g in identities[value])
        return iter((0,i) for i in groups[value])
    discovered={};low={};parent={};separating=Counter();clock=bridges=0
    cut_counts=[0,0];max_increase=0
    for identity in identities:
        root=(0,identity)
        if root in discovered:continue
        clock+=1;discovered[root]=low[root]=clock
        stack=[(root,neighbors(root))]
        while stack:
            node,adjacent=stack[-1]
            other=next(adjacent,None)
            if other is None:
                stack.pop()
                increase=separating[node]-(node not in parent)
                if increase>0:
                    cut_counts[node[0]]+=1;max_increase=max(max_increase,increase)
                if node in parent:
                    p=parent[node]
                    bridges+=low[node]>discovered[p]
                    separating[p]+=low[node]>=discovered[p]
                    low[p]=min(low[p],low[node])
                continue
            if other==parent.get(node):continue
            if other in discovered:
                low[node]=min(low[node],discovered[other]);continue
            parent[other]=node;clock+=1
            discovered[other]=low[other]=clock
            stack.append((other,neighbors(other)))
    return bridges,cut_counts,max_increase


def _group_identity_topology(rows):
    """Connected label components; edges are supplied labels, never independence."""
    identities={};groups={};present=set();missing=set();grouped_rows=0
    for row in rows:
        identity=(row["kind"],row["name"]);group=row["receipt_group"]
        if group is None:missing.add(identity);continue
        present.add(identity);grouped_rows+=1
        identities.setdefault(identity,set()).add(group)
        groups.setdefault(group,set()).add(identity)
    counts={k:0 for k in ("one_identity_one_group","one_identity_many_groups",
                          "many_identities_one_group","many_identities_many_groups")}
    unseen=set(identities);seen_groups=set()
    cyclic_components=tree_components=cycle_rank=max_cycle_rank=0
    while unseen:
        start=unseen.pop();pending=[start];ni=1;ng=0;ne=0
        while pending:
            identity=pending.pop();ne+=len(identities[identity])
            for group in identities[identity]:
                if group in seen_groups:continue
                seen_groups.add(group);ng+=1
                for other in groups[group]:
                    if other in unseen:
                        unseen.remove(other);ni+=1;pending.append(other)
        label=("one_identity" if ni==1 else "many_identities")+("_one_group" if ng==1 else "_many_groups")
        counts[label]+=1
        rank=ne-ni-ng+1
        _require(rank>=0,"invalid connected graph rank")
        cyclic_components+=rank>0;tree_components+=rank==0
        cycle_rank+=rank;max_cycle_rank=max(max_cycle_rank,rank)
    edges=sum(map(len,identities.values()))
    bridges,cuts,max_increase=_bipartite_cut_counts(identities,groups)
    _require(cycle_rank==edges-len(identities)-len(groups)+sum(counts.values()) and 0<=bridges<=edges,"graph invariant mismatch")
    return {"scope":"supplied_bipartite_label_relation_only","components":counts,
            "grouped_logical_identities":len(present),"distinct_group_labels":len(groups),
            "distinct_identity_group_edges":edges,"duplicate_edge_rows":grouped_rows-edges,
            "label_graph_connectivity":{"tree_components":tree_components,"cyclic_components":cyclic_components,
            "independent_graph_cycle_rank":cycle_rank,"max_component_cycle_rank":max_cycle_rank,
            "bridge_edges":bridges,"cycle_participating_edges":edges-bridges,
            "articulation_identity_labels":cuts[0],"articulation_group_labels":cuts[1],
            "max_component_increase_after_one_label_removal":max_increase,
            "evidence_independence_inferred":False},
            "identities_without_group":len(missing-present),"identities_with_mixed_group_presence":len(missing&present),
            "independent_execution_verified":None,"promotion_authorized":False}


def _report(checked,source):
    values=list(checked.values())
    classes={state:{"rows":0,"rows_with_receipt_group":0,"distinct_receipt_groups":0} for state in STATES}
    by_state={state:set() for state in STATES}
    group_states={}
    for row in values:
        state,group=row["state"],row["receipt_group"]
        classes[state]["rows"]+=1
        if group is not None:
            classes[state]["rows_with_receipt_group"]+=1
            by_state[state].add(group)
            group_states.setdefault(group,set()).add(state)
    for state in STATES:classes[state]["distinct_receipt_groups"]=len(by_state[state])
    signatures=Counter(tuple(sorted(states)) for states in group_states.values())
    ungrouped=sum(row["receipt_group"] is None for row in values)
    result=_base("SYNTHETIC_ACCOUNTED" if values else "EMPTY",source,len(values))
    result.update(scope="supplied_synthetic_rows_only",distinct_ids=len(checked),
        distinct_exact_names=len({row["name"] for row in values}),
        distinct_kind_name_identities=len({(row["kind"],row["name"]) for row in values}),
        states=classes,distinct_receipt_groups=len(group_states),
        cross_state_receipt_groups=sum(len(states)>1 for states in group_states.values()),
        receipt_group_identity_topology=_group_identity_topology(values),
        receipt_group_state_signatures=[{"states":list(states),"groups":count} for states,count in sorted(signatures.items())],
        rows_without_receipt_group=ungrouped,
        row_content_sha256=_digest([checked[idx] for idx in sorted(checked)]),
        source_bound_sha256=_digest({"source_commit_claim":source,"rows":[checked[idx] for idx in sorted(checked)]}))
    return result

def _group_delta(old,new):
    """Compare supplied group membership and bindings, not receipt authenticity."""
    def groups(rows):
        result={}
        for idx,row in rows.items():
            group=row["receipt_group"]
            if group is not None:
                result.setdefault(group,{})[idx]=(row["kind"],row["name"],row["state"])
        return result
    a,b=groups(old),groups(new)
    shared=a.keys()&b.keys()
    member_changed=identity_changed=state_changed=unchanged=0
    logical_changed=rekeyed_same_logical=logical_state_changed=0
    for group in shared:
        x,y=a[group],b[group]
        id_churn=x.keys()!=y.keys()
        member_changed+=id_churn
        same_logical=Counter(v[:2] for v in x.values())==Counter(v[:2] for v in y.values())
        logical_changed+=not same_logical
        rekeyed_same_logical+=id_churn and same_logical
        logical_state_changed+=Counter(x.values())!=Counter(y.values())
        common=x.keys()&y.keys()
        identity_changed+=any(x[idx][:2]!=y[idx][:2] for idx in common)
        state_changed+=any(x[idx][2]!=y[idx][2] for idx in common)
        unchanged+=x==y
    gained=lost=changed=0
    for idx in old.keys()&new.keys():
        x,y=old[idx],new[idx]
        if (x["kind"],x["name"])!=(y["kind"],y["name"]):
            continue
        g,h=x["receipt_group"],y["receipt_group"]
        if g!=h:
            gained+=g is None
            lost+=h is None
            changed+=g is not None and h is not None
    return {"scope":"supplied_group_label_membership_only","shared_groups":len(shared),
            "introduced_groups":len(b.keys()-a.keys()),"removed_groups":len(a.keys()-b.keys()),
            "shared_groups_member_ids_changed":member_changed,
            "shared_groups_logical_membership_changed":logical_changed,
            "shared_groups_rekeyed_same_logical_membership":rekeyed_same_logical,
            "shared_groups_logical_state_binding_changed":logical_state_changed,
            "shared_groups_identity_binding_changed":identity_changed,
            "shared_groups_state_binding_changed":state_changed,
            "shared_groups_unchanged_binding":unchanged,
            "stable_identity_group_gained_ids":gained,"stable_identity_group_lost_ids":lost,
            "stable_identity_group_changed_ids":changed,
            "binding_change_counts_may_overlap":True,"receipt_authenticity_verified":False}


def _logical_crosswalk(old,new):
    def collect(rows):
        result={}
        for idx,row in rows.items():result.setdefault((row["kind"],row["name"]),[]).append((idx,row))
        return result
    a,b=collect(old),collect(new);unique=ambiguous=moved=0
    states=Counter()
    labels={k:0 for k in ("became_known","became_missing","changed_known","unchanged_missing","unchanged_known")}
    for key in a.keys()&b.keys():
        if len(a[key])!=1 or len(b[key])!=1:
            ambiguous+=1;continue
        (i,x),(j,y)=a[key][0],b[key][0];unique+=1;moved+=i!=j
        states[x["state"],y["state"]]+=1
        g,h=x["receipt_group"],y["receipt_group"]
        transition=("unchanged_missing" if g is None and h is None else "became_known" if g is None else
                    "became_missing" if h is None else "unchanged_known" if g==h else "changed_known")
        labels[transition]+=1
    return {"scope":"unique_exact_kind_name_supplied_observations_only","retained_unique_both":unique,
            "retained_ambiguous_either":ambiguous,"moved_storage_ids":moved,"same_storage_ids":unique-moved,
            "introduced_logical_identities":len(b.keys()-a.keys()),"removed_logical_identities":len(a.keys()-b.keys()),
            "state_transitions":[{"before":a,"after":b,"rows":n} for (a,b),n in sorted(states.items())],
            "group_label_transitions":labels,"identity_authenticated":False,"receipt_authenticity_verified":False}


def compare(before,after,before_source,after_source):
    _bind(before_source);_bind(after_source)
    old,new=_rows(before),_rows(after)
    counts={"added_ids":len(new.keys()-old.keys()),"removed_ids":len(old.keys()-new.keys()),
            "reassigned_ids":0,"same_identity_changed_evidence_ids":0,"unchanged_ids":0}
    transitions=Counter()
    for idx in old.keys()&new.keys():
        a,b=old[idx],new[idx]
        if (a["kind"],a["name"])!=(b["kind"],b["name"]):counts["reassigned_ids"]+=1
        else:
            transitions[a["state"],b["state"]]+=1
            if (a["state"],a["receipt_group"])!=(b["state"],b["receipt_group"]):counts["same_identity_changed_evidence_ids"]+=1
            else:counts["unchanged_ids"]+=1
    before_report=_report(old,before_source);after_report=_report(new,after_source)
    source_changed=before_source!=after_source
    content_changed=before_report["row_content_sha256"]!=after_report["row_content_sha256"]
    return {"scope":"supplied_synthetic_delta_only","before":before_report,
            "after":after_report,"identity_delta":counts,
            "snapshot_binding":{"source_claim_changed":source_changed,"row_content_changed":content_changed,
                                "same_source_claim_different_observations":not source_changed and content_changed},
            "receipt_group_delta":_group_delta(old,new),
            "unique_logical_identity_crosswalk":_logical_crosswalk(old,new),
            "stable_identity_state_transitions":[{"before":a,"after":b,"rows":n} for (a,b),n in sorted(transitions.items())],
            "independent_execution_verified":None,"promotion_authorized":False,"invocation_authorized":False}

def owner_claim_matrix(total,classes,groups,source_commit):
    """Arithmetic only, with no raw rows or receipt identities.

    Group overlap and independently qualified execution are unknown. A claim
    reconciled to its row denominator is not confirmation of the underlying data.
    """
    _bind(source_commit)
    _require(type(total) is int and 0<=total<=MAX_AGGREGATE_ROWS,"invalid stated row denominator")
    _require(type(classes) is dict and len(classes)<=len(STATES) and all(type(key) is str and key in STATES for key in classes),"invalid class labels")
    _require(type(groups) is dict and len(groups)<=len(classes) and all(type(key) is str and key in classes for key in groups),"invalid group labels")
    _require(all(type(n) is int and 0<=n<=total for n in classes.values()) and sum(classes.values())==total,
             "class counts do not reconcile")
    _require(all(type(n) is int and 0<=n<=classes[key] for key,n in groups.items()),"group count exceeds class")
    r=_base("CLAIM_ARITHMETIC_RECONCILED" if total else "EMPTY_CLAIM",source_commit,total)
    r.update(scope="public_aggregate_claim_arithmetic_only",states={
        state:{"rows":classes.get(state,0),"claimed_receipt_groups":groups.get(state)}
        for state in STATES},
        distinct_receipt_groups=None,receipt_group_overlap="UNKNOWN",
        distinct_ids=None,distinct_exact_names=None,rows_without_receipt_group=None,row_content_sha256=None,
        receipt_group_identity_topology=None)
    return r
