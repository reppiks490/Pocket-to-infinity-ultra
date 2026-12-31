"""Aggregate confidence evidence for supplied synthetic rows or owner claims.

Receipt groups identify repeated evidence labels, not independent execution.
Never consume the real catalog here. Count reconciliation is not promotion.
"""
import hashlib
import json
import re

STATES=("synthetic_task_label","startup_label","bound_declaration","host_declaration",
        "public_api_declaration","missing_evidence","blocked","reference")
MAX_ROWS=10000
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
        _require(type(row) is dict and set(row)=={"id","name","kind","state","receipt_group"},"synthetic row shape invalid")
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
    ungrouped=sum(row["receipt_group"] is None for row in values)
    result=_base("SYNTHETIC_ACCOUNTED" if values else "EMPTY",source,len(values))
    result.update(scope="supplied_synthetic_rows_only",distinct_ids=len(checked),
        distinct_exact_names=len({row["name"] for row in values}),
        distinct_kind_name_identities=len({(row["kind"],row["name"]) for row in values}),
        states=classes,distinct_receipt_groups=len(group_states),
        cross_state_receipt_groups=sum(len(states)>1 for states in group_states.values()),
        rows_without_receipt_group=ungrouped,
        source_bound_sha256=_digest({"source_commit_claim":source,"rows":[checked[idx] for idx in sorted(checked)]}))
    return result

def compare(before,after,before_source,after_source):
    _bind(before_source);_bind(after_source)
    old,new=_rows(before),_rows(after)
    counts={"added_ids":len(new.keys()-old.keys()),"removed_ids":len(old.keys()-new.keys()),
            "reassigned_ids":0,"same_identity_changed_evidence_ids":0,"unchanged_ids":0}
    for idx in old.keys()&new.keys():
        a,b=old[idx],new[idx]
        if (a["kind"],a["name"])!=(b["kind"],b["name"]):counts["reassigned_ids"]+=1
        elif (a["state"],a["receipt_group"])!=(b["state"],b["receipt_group"]):counts["same_identity_changed_evidence_ids"]+=1
        else:counts["unchanged_ids"]+=1
    return {"scope":"supplied_synthetic_delta_only","before":_report(old,before_source),
            "after":_report(new,after_source),"identity_delta":counts,
            "independent_execution_verified":None,"promotion_authorized":False,"invocation_authorized":False}

def owner_claim_matrix(total,classes,groups,source_commit):
    """Arithmetic only, with no raw rows or receipt identities.

    Group overlap and independently qualified execution are unknown. A claim
    reconciled to its row denominator is not confirmation of the underlying data.
    """
    _bind(source_commit)
    _require(type(total) is int and 0<=total<=MAX_ROWS,"invalid stated row denominator")
    _require(type(classes) is dict and set(classes)<=set(STATES),"invalid class labels")
    _require(type(groups) is dict and set(groups)<=set(classes),"invalid group labels")
    _require(all(type(n) is int and 0<=n<=total for n in classes.values()) and sum(classes.values())==total,
             "class counts do not reconcile")
    _require(all(type(n) is int and 0<=n<=classes[key] for key,n in groups.items()),"group count exceeds class")
    r=_base("CLAIM_ARITHMETIC_RECONCILED" if total else "EMPTY_CLAIM",source_commit,total)
    r.update(scope="public_aggregate_claim_arithmetic_only",states={
        state:{"rows":classes.get(state,0),"claimed_receipt_groups":groups.get(state)}
        for state in STATES},
        distinct_receipt_groups=None,receipt_group_overlap="UNKNOWN",
        distinct_ids=None,distinct_exact_names=None,rows_without_receipt_group=None)
    return r
