"""Compose exact structural and observed-history evidence, never authorization."""
from pathlib import Path
import registry_audit as structure
import registry_version_audit as history


def compare_compatibility(files):
    """Assess a caller-ordered sequence of explicitly supplied checkpointed copies.

    The components answer different questions. A clean record history is
    insufficient when invocation relationships are missing or inconsistent.
    Legacy inputs keep observed record evidence but cannot receive a clean
    structural verdict. Both component receipts must bind the same bytes.
    """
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
    review=observed["status"]!="OBSERVED_BINDINGS_CONTINUOUS"
    for path,receipt in zip(paths,observed["snapshots"]):
        stage={"sha256":receipt["sha256"],"bytes":receipt["bytes"],
               "records":receipt["records"],"structural_status":"UNVERIFIED",
               "ambiguous_name_resolution":None,"numeric_lookup_limited":None}
        try:
            result=structure.audit(path)
        except structure.AuditRefusal:
            # Missing legacy tables, invalid structure or an exceeded scan
            # budget are not permissions and cannot produce a passing stage.
            review=True
        else:
            structure.require(result["snapshot_sha256"]==receipt["sha256"] and
                              result["snapshot_bytes"]==receipt["bytes"],
                              "history and structural snapshots disagree")
            stage["structural_status"]=result["status"]
            stage["ambiguous_name_resolution"]=any(result["name_resolution"].values())
            stage["numeric_lookup_limited"]=result["numeric_lookup"]["status"]!="within_limit"
            review|=(result["status"]!="CONSISTENT" or stage["ambiguous_name_resolution"]
                      or stage["numeric_lookup_limited"])
        stages.append(stage)
    try:
        structure.require(all(structure.snapshot(path)==before for path,before in zip(paths,initial)),
                          "snapshot changed across combined compatibility checks")
    except (OSError,RuntimeError):
        raise structure.AuditRefusal("snapshot changed across combined compatibility checks") from None
    return {"schema_version":1,"status":"REVIEW" if review else "OBSERVED_STRUCTURE_AND_HISTORY_CHECKED",
            "stages":stages,"observed_history_status":observed["status"],
            "observed_history_counts":observed["counts"],
            "scope":"supplied_observed_snapshots_only","chronology_authenticated":False,
            "execution_authorized":False,"cross_snapshot_invocation_authorized":False}
