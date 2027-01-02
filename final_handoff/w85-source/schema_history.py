"""Caller-ordered flat synthetic schema observations; no authenticated chronology."""
from schema_compatibility import compare
def compare_history(stages):
    if type(stages) not in (list,tuple) or not 2<=len(stages)<=8:raise ValueError("bounded ordered schema stages required")
    if any(type(x) not in (list,tuple) or len(x)!=2 for x in stages):raise ValueError("ordinary schema stage required")
    transitions=[compare(a[0],b[0],a[1],b[1]) for a,b in zip(stages,stages[1:])]
    endpoint=compare(stages[0][0],stages[-1][0],stages[0][1],stages[-1][1])
    req=sum(bool(t["request"]["breaking_count"]) for t in transitions)
    res=sum(bool(t["result"]["breaking_count"]) for t in transitions)
    exact=endpoint["old_schema_sha256"]==endpoint["new_schema_sha256"]
    return {"scope":"supplied_synthetic_flat_schema_history_only","status":"REVIEW_REQUIRED" if req or res else "SYNTHETIC_HISTORY_CHECKED",
            "breaking_request_transitions":req,"breaking_result_transitions":res,"stage_count":len(stages),
            "endpoint_exact_schema_equal":exact,"endpoint_schema_restored_with_breakage":bool(exact and (req or res)),
            "transitions":transitions,"endpoint":endpoint,"chronology_authenticated":False,"intervening_states_inferred":False,
            "source_authenticity_verified":False,"execution_authorized":False,"invocation_authorized":False}
