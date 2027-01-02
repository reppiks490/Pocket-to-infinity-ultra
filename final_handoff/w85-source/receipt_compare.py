"""Strict synthetic receipt comparison, not independent execution qualification.

Caller supplies reference receipt and an explicit artifact comparison scope.
No artifact/provider/native runtime access; hashes are unverified labels.
"""
import re

MAX_RECEIPTS=4096
MAX_COUNT=1_000_000
HASH=re.compile(r"[0-9a-f]{64}\Z")
HEAD=re.compile(r"[0-9a-f]{40}\Z")
RUN=re.compile(r"[0-9a-f]{32}\Z")
RUNTIME=re.compile(r"[A-Za-z0-9_.+-]{1,80}\Z")
CODE=re.compile(r"[A-Z][A-Z0-9_]{0,79}\Z")
BIND=("source_head","source_sha256","generation","route_sha256","arguments_sha256","schema_sha256")
KEYS={"scope",*BIND,"platform","runtime","status","count","result_sha256","artifact_sha256",
      "refusal_code","run_id","receipt_group"}

def match(pattern,value):return type(value) is str and pattern.fullmatch(value) is not None
def valid(r):
    if type(r) is not dict or len(r)!=len(KEYS) or any(type(k) is not str or k not in KEYS for k in r) or type(r["scope"]) is not str or r["scope"]!="synthetic_fixture":return False
    if not (match(HEAD,r["source_head"]) and all(match(HASH,r[key]) for key in
            ("source_sha256","route_sha256","arguments_sha256","schema_sha256","receipt_group"))
            and type(r["generation"]) is int and 0<=r["generation"]<2**53
            and type(r["count"]) is int and 0<=r["count"]<=MAX_COUNT
            and type(r["platform"]) is str and r["platform"] in ("linux","windows","macos")
            and match(RUNTIME,r["runtime"]) and match(RUN,r["run_id"]) and type(r["status"]) is str):
        return False
    if r["status"]=="PASSED":
        return r["count"]>0 and match(HASH,r["result_sha256"]) and (
            r["artifact_sha256"] is None or match(HASH,r["artifact_sha256"])) and r["refusal_code"] is None
    if r["status"]=="REFUSED":
        return r["result_sha256"] is None and r["artifact_sha256"] is None and match(CODE,r["refusal_code"])
    return False

def compare(baseline,receipts,*,artifact_mode):
    if not valid(baseline) or type(artifact_mode) is not str or artifact_mode not in ("exact","semantic","none"):
        raise ValueError("invalid synthetic reference or artifact mode")
    if ((artifact_mode=="none") != (baseline["artifact_sha256"] is None)):
        raise ValueError("artifact scope conflicts with reference receipt")
    if type(receipts) not in (list,tuple) or len(receipts)>MAX_RECEIPTS:
        raise ValueError("bounded synthetic receipts required")
    # Resolve contradictory valid labels before counting any match. A
    # singleton first-wins pass can count a conflict solely by arrival order.
    # One run label must bind all fields (even in semantic mode); group labels
    # may vary only in run ID and, under semantic scope, artifact bytes.
    checked=[valid(row) for row in receipts]
    common=(*BIND,"platform","runtime","status","count","result_sha256","refusal_code")
    run_keys=(*common,"receipt_group","artifact_sha256")
    group_keys=common if artifact_mode=="semantic" else (*common,"artifact_sha256")
    run_claims={};group_claims={};run_conflicts=set();group_conflicts=set()
    def track(row):
        for label,keys,claims,conflicts in (
            ("run_id",run_keys,run_claims,run_conflicts),
            ("receipt_group",group_keys,group_claims,group_conflicts)):
            key=row[label];claim=tuple(row[field] for field in keys)
            if key in claims and claims[key]!=claim:conflicts.add(key)
            else:claims[key]=claim
    track(baseline)
    for row,ok in zip(receipts,checked):
        if ok:track(row)
    touched_groups={row["receipt_group"] for row,ok in zip(receipts,checked) if ok and row["run_id"] in run_conflicts}
    if baseline["run_id"] in run_conflicts:touched_groups.add(baseline["receipt_group"])
    run_ids={baseline["run_id"]};groups={baseline["receipt_group"]}
    outcomes=[];matched=0
    group_artifacts={}
    missing_groups=set()
    for index,(row,ok) in enumerate(zip(receipts,checked)):
        reason=None;status="REFUSED"
        if not ok:reason="INVALID_RECEIPT"
        elif row["run_id"] in run_conflicts:reason="CONFLICTING_RUN_LABEL"
        elif row["receipt_group"] in group_conflicts:reason="CONFLICTING_GROUP_LABEL"
        elif row["run_id"] in run_ids:reason="DUPLICATE_RUN_ID"
        else:
            run_ids.add(row["run_id"])
            if any(row[key]!=baseline[key] for key in BIND):reason="BINDING_MISMATCH"
            elif row["platform"]!=baseline["platform"] or row["runtime"]!=baseline["runtime"]:reason="PLATFORM_MISMATCH"
            elif any(row[key]!=baseline[key] for key in ("status","count","result_sha256","refusal_code")):
                reason="RESULT_MISMATCH"
            elif artifact_mode!="none" and row["artifact_sha256"] is None:
                missing_groups.add(row["receipt_group"])
                reason="INVALID_RECEIPT"
            elif artifact_mode in ("exact","none") and row["artifact_sha256"]!=baseline["artifact_sha256"]:
                reason="ARTIFACT_MISMATCH"
            else:
                group=row["receipt_group"]
                # Successful independent labels remain counted once, but
                # classify all eligible runs in that group, irrespective of
                # arrival order. The reference's own group is never counted.
                if group!=baseline["receipt_group"]:
                    evidence=("not_applicable" if artifact_mode=="none" else
                              "exact" if row["artifact_sha256"]==baseline["artifact_sha256"] else "variant")
                    group_artifacts.setdefault(group,set()).add(evidence)
                if group in groups:reason="REPEATED_GROUP_LABEL"
                else:
                    groups.add(group)
                    matched+=1
                    status=("SEMANTIC_MATCH_ARTIFACT_VARIES" if artifact_mode=="semantic" and
                            row["artifact_sha256"]!=baseline["artifact_sha256"] else "EXACT_MATCH")
        outcomes.append({"index":index,"status":status,"reason":reason})
    evidence_counts={"exact_only":0,"variant_only":0,"exact_and_variant":0,"not_applicable":0}
    for seen in group_artifacts.values():
        label=("exact_and_variant" if seen=={"exact","variant"} else
               "exact_only" if seen=={"exact"} else
               "variant_only" if seen=={"variant"} else "not_applicable")
        evidence_counts[label]+=1
    contaminated=len(group_artifacts.keys() & touched_groups)
    reference_conflicted=baseline["run_id"] in run_conflicts or baseline["receipt_group"] in group_conflicts or baseline["receipt_group"] in touched_groups
    return {"scope":"supplied_synthetic_receipt_labels_only","artifact_mode":artifact_mode,
            "comparisons":outcomes,"submitted_receipt_rows":len(receipts),
            "matching_distinct_group_labels":matched,
            "matching_group_artifact_evidence":evidence_counts,
            "missing_artifact_evidence":{"matching_groups_with_missing_labels":len(missing_groups & group_artifacts.keys()),
                                         "unmatched_groups_with_missing_labels":len(missing_groups - group_artifacts.keys() - {baseline["receipt_group"]}),
                                         "reference_group_has_missing_label":baseline["receipt_group"] in missing_groups},
            "matching_groups_with_conflicting_run_labels":contaminated,
            "matching_groups_without_observed_label_conflict":None if reference_conflicted else matched-contaminated,
            "reference_group_touched_by_conflicting_run_label":baseline["receipt_group"] in touched_groups,
            "conflicting_run_labels":len(run_conflicts),"conflicting_group_labels":len(group_conflicts),
            "reference_run_label_conflicted":baseline["run_id"] in run_conflicts,
            "reference_group_label_conflicted":baseline["receipt_group"] in group_conflicts,
            "reference_conflict_requires_review":reference_conflicted,
            "independent_executions_verified":None,"execution_authorized":False,"invocation_authorized":False}
