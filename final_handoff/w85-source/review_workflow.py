"""Compose synthetic advisory discovery, coverage evidence and plan-only proof.

Neither a real registry reader nor a gateway; no backend or actual authorization.
Expected pins are caller-supplied fixture fingerprints, not authenticated authority.
"""
import re
import unicodedata
import coverage_matrix as coverage
import intent_retrieval as intent
import route_policy_proof as policy

HASH=re.compile(r"[0-9a-f]{64}\Z")
COMMIT=re.compile(r"[0-9a-f]{40}\Z")
REASONS={"INVALID_SYNTHETIC_INPUT","SNAPSHOT_PIN_MISMATCH","DISCOVERY_ABSTAINED",
         "CANDIDATE_ROUTE_MISMATCH","COVERAGE_CONTEXT_MISMATCH","COVERAGE_REVIEW_REQUIRED",
         "INVALID_CONTEXT","INVALID_REQUEST","MODE_DENIED","UNKNOWN_SOURCE","AMBIGUOUS_ROUTE",
         "ROUTE_STATE","MISSING_PERMISSION","IDENTITY_OR_VERSION_MISMATCH","WIRE_REFUSED"}

def _match(pattern,value):return type(value) is str and pattern.fullmatch(value) is not None

def review(*,query,descriptors,coverage_rows,source_commit,expected_pins,context,request,raw,schema):
    result={"status":"REVIEW","reason":"INVALID_SYNTHETIC_INPUT","scope":"synthetic_review_only",
            "source_commit_claim":None,"descriptor_sha256":None,"coverage_sha256":None,
            "discovery_status":"NOT_CHECKED","coverage_status":"NOT_CHECKED","selected_id":None,"plan":None,
            "independent_execution_verified":None,"execution_authorized":False,
            "invocation_authorized":False,"promotion_authorized":False}
    if not policy.ordinary_keys(expected_pins,{"descriptor_sha256","coverage_sha256"}) or not all(
            _match(HASH,v) for v in expected_pins.values()) or not _match(COMMIT,source_commit):
        return result
    result["source_commit_claim"]=source_commit
    try:
        index=intent.prepare(descriptors)
        cov=coverage.report(coverage_rows,source_commit)
        result["descriptor_sha256"]=index.snapshot_sha256
        result["coverage_sha256"]=cov["source_bound_sha256"]
        result["coverage_status"]=cov["status"]
        if any(result[k]!=v for k,v in expected_pins.items()):
            result["reason"]="SNAPSHOT_PIN_MISMATCH";return result
        found=index.rank(query,k=10)
        result["discovery_status"]=found["status"]
        if found["status"]!="DISCOVERY_ONLY":
            result["reason"]="DISCOVERY_ABSTAINED";return result
        selected=found["suggested_id"]
        result["selected_id"]=selected
        descriptor=next((d for d in descriptors if d["id"]==selected),None)
        row=next((r for r in coverage_rows if r["id"]==selected),None)
        if (descriptor is None or row is None or descriptor["name"]!=row["name"] or
                row["kind"] not in ("local","remote") or
                row["state"] not in ("bound_declaration","synthetic_task_label")):
            result["reason"]="COVERAGE_REVIEW_REQUIRED";return result
        # The descriptor set may omit another bound coverage row. Do not
        # let a caller's uniqueness flag override that observed ambiguity.
        # Keep exact case preference and exclude non-route reference rows.
        identity=unicodedata.normalize("NFKC",row["name"])
        if any(other["id"]!=selected and other["kind"] in ("local","remote") and
               unicodedata.normalize("NFKC",other["name"])==identity for other in coverage_rows):
            result["reason"]="COVERAGE_REVIEW_REQUIRED";return result
        if (type(context) is not dict or type(request) is not dict or
                context.get("route_id")!=descriptor["name"] or request.get("route_id")!=descriptor["name"]):
            result["reason"]="CANDIDATE_ROUTE_MISMATCH";return result
        if context.get("snapshot_sha256")!=cov["source_bound_sha256"] or request.get("snapshot_sha256")!=cov["source_bound_sha256"]:
            result["reason"]="COVERAGE_CONTEXT_MISMATCH";return result
        plan=policy.build_plan(context,request,raw,schema)
        if plan["status"]!="PLAN_ONLY":
            result["reason"]=plan["reason"];return result
        result.update(status="PLAN_ONLY",reason=None,plan=plan)
        return result
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError):
        return result


def summary(receipt):
    """Fixed text labels for this review receipt, not a display of source text."""
    if type(receipt) is not dict or type(receipt.get("scope")) is not str or receipt.get("scope")!="synthetic_review_only":
        return "Synthetic review: INVALID RECEIPT\nExecution authorization: NO\nPlan: none"
    plan=receipt.get("plan")
    receipt_keys={"status","reason","scope","source_commit_claim","descriptor_sha256","coverage_sha256",
                  "discovery_status","coverage_status","selected_id","plan","independent_execution_verified",
                  "execution_authorized","invocation_authorized","promotion_authorized"}
    plan_keys={"status","reason","scope","mode","source_sha256","snapshot_sha256","route_sha256",
               "epoch","wire_sha256","schema_sha256","plan_sha256","execution_authorized",
               "invocation_authorized","mock_result_count"}
    selected=receipt.get("selected_id")
    ok=(policy.ordinary_keys(receipt,receipt_keys) and all(type(receipt.get(k)) is str for k in ("status","scope","discovery_status","coverage_status")) and receipt.get("status")=="PLAN_ONLY"
        and receipt.get("reason") is None and receipt.get("discovery_status")=="DISCOVERY_ONLY"
        and receipt.get("coverage_status")=="SYNTHETIC_ACCOUNTED"
        and type(selected) is int and 0<=selected<10**18
        and _match(COMMIT,receipt.get("source_commit_claim"))
        and receipt.get("independent_execution_verified") is None
        and all(receipt.get(key) is False for key in ("execution_authorized","invocation_authorized","promotion_authorized"))
        and policy.ordinary_keys(plan,plan_keys) and all(type(plan.get(k)) is str for k in ("status","scope","mode")) and plan.get("status")=="PLAN_ONLY"
        and plan.get("scope")=="synthetic_fixture_only" and plan.get("mode")=="plan"
        and plan.get("reason") is None and type(plan.get("epoch")) is int and 0<=plan["epoch"]<2**53
        and type(plan.get("mock_result_count")) is int and plan["mock_result_count"]==0
        and all(plan.get(key) is False for key in ("execution_authorized","invocation_authorized"))
        and all(_match(HASH,plan.get(k)) for k in ("plan_sha256","source_sha256","snapshot_sha256","route_sha256","wire_sha256","schema_sha256"))
        and _match(HASH,receipt.get("descriptor_sha256"))
        and _match(HASH,receipt.get("coverage_sha256")) and plan.get("snapshot_sha256")==receipt.get("coverage_sha256"))
    reason=receipt.get("reason")
    reason=reason if type(reason) is str and reason in REASONS else "UNVERIFIED"
    selected=receipt.get("selected_id")
    return "\n".join([
        "Synthetic review: "+("PLAN ONLY" if ok else "REVIEW REQUIRED"),
        "Candidate ID (advisory): "+(str(selected) if ok else "none"),
        "Coverage: declared evidence, independent execution UNKNOWN",
        "Plan: "+("supplied plan-only shape; replay unverified" if ok else "none"),
        "Reason: "+("supplied receipt structure only" if ok else reason),
        "Execution authorization: NO",
    ])
