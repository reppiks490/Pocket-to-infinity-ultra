"""Compose exact structural and observed-history evidence, never authorization."""
from pathlib import Path
import registry_audit as structure
import registry_version_audit as history
import registry_route_metadata as route


def compare_compatibility(files, *, require_complete_metadata=False):
    """Assess a caller-ordered sequence of explicitly supplied checkpointed copies.

    The components answer different questions. A clean record history is
    insufficient when invocation relationships are missing or inconsistent.
    Legacy inputs keep the original structural verdict and explicitly unknown
    optional metadata. Callers requiring complete metadata must opt into the
    strict policy; both component receipts must bind the same bytes.
    """
    structure.require(type(require_complete_metadata) is bool,
                      "invalid complete metadata policy")
    structure.require(type(files) in (list,tuple) and
                      2<=len(files)<=history.MAX_HISTORY_SNAPSHOTS,
                      "history requires two to eight explicitly ordered copies")
    try:
        paths=[Path(path).absolute() for path in files]
        initial=[structure.snapshot(path) for path in paths]
    except (OSError,ValueError,TypeError,RuntimeError):
        raise structure.AuditRefusal("compatibility snapshot unavailable") from None
    observed=history.compare_history(paths)
    stages=[]
    route_stages=[]
    reference_stages=[]
    reference_metadata_stages=[]
    structural_counts=[]
    route_rows=0
    reference_rows=0
    reference_metadata_rows=0
    metadata_budget=min(history.MAX_HISTORY_RECORDS,route.MAX_HISTORY_ROWS)
    work_budget=route.MetadataWorkBudget(route.MAX_HISTORY_METADATA_BYTES)
    review=observed["status"]!="OBSERVED_BINDINGS_CONTINUOUS"
    for path,receipt,before in zip(paths,observed["snapshots"],initial):
        stage={"sha256":receipt["sha256"],"bytes":receipt["bytes"],
               "records":receipt["records"],"structural_status":"UNVERIFIED",
               "ambiguous_name_resolution":None,"numeric_lookup_limited":None,
               "schema_sha256":None,"name_selector_limited":None}
        try:
            result=structure.audit(path)
        except structure.AuditRefusal:
            # Missing legacy tables, invalid structure or an exceeded scan
            # budget are not permissions and cannot produce a passing stage.
            review=True
            structural_counts.append(None)
            route_stages.append(("STRUCTURE_UNVERIFIED",None))
            reference_stages.append(("STRUCTURE_UNVERIFIED",None))
            reference_metadata_stages.append(("STRUCTURE_UNVERIFIED",None))
        else:
            structure.require(result["snapshot_sha256"]==receipt["sha256"] and
                              result["snapshot_bytes"]==receipt["bytes"],
                              "history and structural snapshots disagree")
            structural_counts.append(result["tables"])
            structure.require(result["tables"]["records"]["rows"]==receipt["records"],
                              "history and structural record counts disagree")
            pin=result["tables"]["records"]["id_set_sha256"]
            structure.require(pin is not None and receipt.get("id_set_sha256")==pin,
                              "history and structural ID sets disagree")
            identity_pin=result["tables"]["records"]["identity_projection_sha256"]
            structure.require(identity_pin is not None and receipt.get("identity_projection_sha256")==identity_pin,
                              "history and structural identity projections disagree")
            stage["identity_projection_sha256"]=identity_pin
            stage["structural_status"]=result["status"]
            stage["schema_sha256"]=result["catalog_schema"]["sha256"]
            stage["ambiguous_name_resolution"]=any(result["name_resolution"].values())
            stage["numeric_lookup_limited"]=result["numeric_lookup"]["status"]!="within_limit"
            stage["name_selector_limited"]=result["name_selector"]["status"]=="limited"
            review|=(result["status"]!="CONSISTENT" or stage["ambiguous_name_resolution"]
                      or stage["numeric_lookup_limited"] or stage["name_selector_limited"])
            metadata=route.read_route_metadata(path,before,row_limit=metadata_budget-route_rows,work_budget=work_budget)
            if metadata[1] is not None:
                route_rows+=len(metadata[1])
                structure.require(route_rows<=metadata_budget,"route metadata history row budget exceeded")
            route_stages.append(metadata)
            reference=route.read_reference_membership(path,before,row_limit=metadata_budget-reference_rows)
            if reference[1] is not None:
                reference_rows+=len(reference[1])
                structure.require(reference_rows<=metadata_budget,"reference membership history row budget exceeded")
            reference_stages.append(reference)
            reference_metadata=route.read_reference_metadata(path,before,row_limit=metadata_budget-reference_metadata_rows,work_budget=work_budget)
            if reference_metadata[1] is not None:
                reference_metadata_rows+=len(reference_metadata[1])
                structure.require(reference_metadata_rows<=metadata_budget,"reference metadata history row budget exceeded")
            reference_metadata_stages.append(reference_metadata)
        stages.append(stage)
    try:
        structure.require(all(structure.snapshot(path)==before for path,before in zip(paths,initial)),
                          "snapshot changed across combined compatibility checks")
    except (OSError,RuntimeError):
        raise structure.AuditRefusal("snapshot changed across combined compatibility checks") from None
    schemas=[s["schema_sha256"] for s in stages]
    changed=sum(a!=b for a,b in zip(schemas,schemas[1:]) if a is not None and b is not None)
    # A later observed DDL digest can differ across an unverified stage.
    # Count the difference without inventing an adjacent transition or
    # assuming what happened inside the gap.
    known=[(i,digest) for i,digest in enumerate(schemas) if digest is not None]
    nonadjacent=sum(bi>ai+1 and a!=b for (ai,a),(bi,b) in zip(known,known[1:]))
    schema_history={"scope":"exact_table_owned_ddl_only",
                    "changed_observed_transitions":changed,
                    "changed_nonadjacent_observations":nonadjacent,
                    "unverified_stages":sum(x is None for x in schemas),
                    "endpoint_restored_after_observed_change":bool((changed or nonadjacent) and schemas[0] is not None and schemas[0]==schemas[-1]),
                    "semantic_equivalence_verified":False}
    review |= bool(changed or nonadjacent or schema_history["unverified_stages"])
    route_history=route.compare_metadata(route_stages)
    # Legacy identity-only schemas keep the structural result, with a separate
    # explicit unverified metadata status. Observed drift or invalid metadata
    # cannot produce a clean compatibility verdict.
    review |= bool(route_history["status"]=="REVIEW" or route_history["invalid_or_refused_stages"])
    reference_history=route.compare_reference_membership(reference_stages)
    review |= bool(reference_history["status"]=="REVIEW" or reference_history["invalid_or_refused_stages"])
    reference_metadata_history=route.compare_reference_metadata(reference_metadata_stages)
    review |= bool(reference_metadata_history["status"]=="REVIEW" or reference_metadata_history["invalid_or_refused_stages"])
    # Each independently observed projection must reconcile with the exact
    # structural receipt. In particular same-cardinality reference sets can
    # still disagree. Unobserved legacy fields are not empty observations.
    for counts,metadata,membership,reference in zip(structural_counts,route_stages,
                                                       reference_stages,reference_metadata_stages):
        if counts is None:continue
        if metadata[0]=="OBSERVED":
            structure.require(len(metadata[1])==counts["invoke_registry"]["rows"],
                              "route metadata count disagrees with structural receipt")
            structure.require(counts["invoke_registry"]["id_set_sha256"]==structure.id_set_digest(metadata[1]),
                              "route metadata ID set disagrees with structural receipt")
        if membership[0]=="OBSERVED" and reference[0]=="OBSERVED":
            structure.require(membership[1]==reference[1].keys(),
                              "reference membership and metadata disagree")
        if membership[0]=="OBSERVED":
            structure.require(len(membership[1])==counts["ref_install"]["rows"],
                              "reference membership count disagrees with structural receipt")
            structure.require(counts["ref_install"]["id_set_sha256"]==structure.id_set_digest(membership[1]),
                              "reference membership ID set disagrees with structural receipt")
        if reference[0]=="OBSERVED":
            structure.require(len(reference[1])==counts["ref_install"]["rows"],
                              "reference metadata count disagrees with structural receipt")
            structure.require(counts["ref_install"]["id_set_sha256"]==structure.id_set_digest(reference[1]),
                              "reference metadata ID set disagrees with structural receipt")
    # Preserve legacy structural passes without treating missing optional
    # columns as observed metadata. A strict consumer can demand full stage
    # coverage; even a fully observed result can still require review.
    component_histories={"route_metadata":route_history,
                         "reference_membership":reference_history,
                         "reference_metadata":reference_metadata_history}
    observed_counts={key:sum(status=="OBSERVED" for status in report["stage_statuses"])
                     for key,report in component_histories.items()}
    incomplete=[key for key,count in observed_counts.items() if count!=len(stages)]
    coverage={"scope":"explicit_optional_metadata_surfaces_only",
              "stage_count":len(stages),"observed_stage_counts":observed_counts,
              "incomplete_components":incomplete,"complete":not incomplete,
              "required":require_complete_metadata,"execution_authorized":False}
    if require_complete_metadata and incomplete:review=True
    return {"schema_version":1,"status":"REVIEW" if review else "OBSERVED_STRUCTURE_AND_HISTORY_CHECKED",
            "evidence_coverage":coverage,
            "stages":stages,"schema_history":schema_history,"route_metadata_history":route_history,"reference_membership_history":reference_history,"reference_metadata_history":reference_metadata_history,"observed_history_status":observed["status"],
            "observed_history_counts":observed["counts"],"observed_identity_crosswalk":observed["identity_crosswalk"],
            "observed_adjacent_identity_move_topology":observed["adjacent_identity_move_topology"],
            "observed_adjacent_identity_motion":observed["adjacent_identity_motion"],
            "observed_adjacent_identity_move_slot_occupancy":observed["adjacent_identity_move_slot_occupancy"],
            "observed_slot_lifecycle":observed["observed_slot_lifecycle"],
            "observed_name_resolution_history":observed["observed_name_resolution_history"],
            "observed_decimal_selector_history":observed["observed_decimal_selector_history"],
            "scope":"supplied_observed_snapshots_only","chronology_authenticated":False,
            "execution_authorized":False,"cross_snapshot_invocation_authorized":False}
