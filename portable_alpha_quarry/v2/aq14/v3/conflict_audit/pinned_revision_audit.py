"""Single-source, offline DataCite minimized receipt edition comparison."""
import hashlib,json,pathlib,sys,types
PIN="dfd9787ee75f0a7ce8b405925463e7b4ffd63c6839aefcbd76410cc1c695c985"
PIN_COMMIT="83303f4eb1a165170e43f4a54a59eb66f258da96"
AQ01_COMMIT="bb022d24b3bb1eccf4b39a7ec82547446bf6cc64"
MAX_BYTES=1048576
FIELDS=("doi","record_type","resource_type_general","state","metadata_version","created","updated","registered")
DESCRIPTOR_FIELDS=tuple(k for k in FIELDS if k not in ("metadata_version","updated"))
class Refusal(ValueError):
    def __init__(self,code,index=None,detail=None):
        self.code=code;self.index=index;self.detail=detail
def fail(c,index=None,detail=None):raise Refusal(c,index,detail)
def canonical(obj):return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
def sha(obj):return hashlib.sha256(canonical(obj)).hexdigest()
def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:fail("duplicate_json_key")
        result[k]=v
    return result
def checker():
    with pathlib.Path(__file__).with_name("pinned_datacite_receipt.py").open("rb") as f:raw=f.read(32769)
    if len(raw)>32768 or hashlib.sha256(raw).hexdigest()!=PIN:fail("checker_pin")
    m=types.ModuleType("pinned_datacite_receipt")
    exec(compile(raw,"<fixed-reviewed-aq14-datacite>","exec"),m.__dict__)
    return m
def exact(obj,fields,c,index=None):
    if type(obj) is not dict or set(obj)!=set(fields):fail(c,index)
def order(before,after):
    return "increased" if before<after else "decreased" if before>after else "equal"
def prior_state(items,k,new):
    matches=[i for i,e in enumerate(items) if e[k]==new]
    state="unchanged" if matches and matches[-1]==len(items)-1 else "returned_to_prior" if matches else "changed"
    return state,matches
def audit(req):
    exact(req,("editions","handoff_index"),"request_schema")
    es=req["editions"];handoff=req["handoff_index"]
    if type(es) is not list or not 2<=len(es)<=16:fail("edition_count")
    if type(handoff) is not int or not 0<=handoff<len(es):fail("handoff_index")
    dc=checker();out=[];comparisons=[];prior_local=None;identity=None
    for i,e in enumerate(es):
        exact(e,("receipt","local_recorded_at"),"edition_schema",i)
        r=e["receipt"]
        if len(canonical(r))>dc.MAX_BYTES:fail("receipt_limit",i)
        try:validated=dc.check(r)
        except dc.Refusal as exc:fail("receipt_refused",i,str(exc))
        try:local=dc.instant(e["local_recorded_at"])
        except dc.Refusal:fail("local_timestamp",i)
        claimed=dc.instant(validated["retrieved_at"])
        if prior_local is not None and local<=prior_local:fail("local_order",i)
        if claimed>local:fail("retrieval_after_local",i)
        prior_local=local
        if identity is not None and identity!=validated["doi"]:fail("doi_mismatch",i)
        identity=validated["doi"]
        selected={k:validated[k] for k in FIELDS}
        descriptor={k:validated[k] for k in DESCRIPTOR_FIELDS}
        edition={"index":i,"local_recorded_at":dc.canonical_time(local),"claimed_retrieved_at":validated["retrieved_at"],
                 "canonical_input_sha256":sha(r),"selected":selected,"selected_sha256":sha(selected),
                 "descriptor":descriptor,"descriptor_sha256":sha(descriptor),
                 "validated_receipt":validated}
        if out:
            prev=out[-1];pv=prev["selected"]
            state,prior=prior_state(out,"selected",selected)
            dstate,dprior=prior_state(out,"descriptor",descriptor)
            changes={k:{"before":pv[k],"after":selected[k]} for k in FIELDS if pv[k]!=selected[k]}
            src=order(prev["claimed_retrieved_at"],edition["claimed_retrieved_at"])
            ver=order(pv["metadata_version"],selected["metadata_version"])
            upd=order(pv["updated"],selected["updated"])
            flags=[]
            if src=="decreased":flags.append("older_claimed_retrieval_observed_later_locally")
            if src=="equal" and changes:flags.append("equal_claimed_retrieval_different_selected_state")
            if ver=="decreased":flags.append("metadata_version_decrease_in_local_sequence")
            if upd=="decreased":flags.append("updated_timestamp_decrease_in_local_sequence")
            if pv["created"]!=selected["created"]:flags.append("created_timestamp_changed")
            if pv["registered"] is not None and selected["registered"] is None:flags.append("registered_became_unknown")
            comparisons.append({"before_index":i-1,"after_index":i,"selected_state":state,
              "matching_prior_indices":prior,"descriptor_state":dstate,"descriptor_matching_prior_indices":dprior,
              "changes":changes,"source_retrieval_order":src,"metadata_version_order":ver,"updated_order":upd,"flags":flags})
        out.append(edition)
    chosen=out[handoff]
    return {"schema":"AQ14-V3-single-datacite-editions-1","status":"receipt_sequence_consistent",
        "doi":identity,"source":"DataCite Public REST API singleton (caller asserted)","local_times_caller_asserted":True,
        "linked_dataset_rights":"unknown","transport_authenticated":False,"doi_existence_verified":False,
        "historical_availability_verified":False,"dataset_content_version":"not_collected",
        "checker_commit":PIN_COMMIT,"checker_sha256":PIN,"editions":out,"comparisons":comparisons,
        "aq01_handoff":{"reviewed_interface_commit":AQ01_COMMIT,"edition_index":handoff,
               "canonical_input_sha256":chosen["canonical_input_sha256"],
               "input":{"receipts":[es[handoff]["receipt"]],"records":[],"claims":[]},
               "doi_subset_compatible":len(identity.split("/",1)[1])<=200,"ready_for_execution":False,"required_next_input":"Supply 1..128 caller-authored AQ01 claims; do not invent a claim or combine repeated DOI editions automatically."},
        "scope":"Local supplied metadata comparison only; neither progression, recurrence nor timestamp order establishes actual source history or truth."}
def main():
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    try:
        if len(raw)>MAX_BYTES:fail("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail("nonfinite"))
        result=audit(req);code=0
    except Refusal as exc:
        result={"error":exc.code}
        if exc.index is not None:result["edition_index"]=exc.index
        if exc.detail is not None:result["checker_error"]=exc.detail
        code=2
    except (ValueError,TypeError,KeyError,RecursionError,UnicodeError,OSError,OverflowError):
        result={"error":"invalid_request"};code=2
    sys.stdout.buffer.write(canonical(result)+b"\n");return code
if __name__=="__main__":sys.exit(main())
