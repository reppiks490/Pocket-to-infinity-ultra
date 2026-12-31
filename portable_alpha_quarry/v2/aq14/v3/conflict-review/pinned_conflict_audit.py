"""Offline exact single-DataCite receipt cohort disagreement audit, no winner."""
import hashlib,json,pathlib,sys,types
PINS={"pinned_revision_audit.py":"6efaf627f0e7a4fcd00cdee6ad39182ad35cdaec900a3f2e53c14b18c5c8b46f",
      "pinned_datacite_receipt.py":"dfd9787ee75f0a7ce8b405925463e7b4ffd63c6839aefcbd76410cc1c695c985"}
PARENT="7a67ab910ef34abb7017ff61a837f86fc9e0fca7"
MAX_BYTES=1048576
class Refusal(ValueError):
    def __init__(self,code,index=None,detail=None):self.code=code;self.index=index;self.detail=detail
def fail(c,index=None,detail=None):raise Refusal(c,index,detail)
def compact(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def sha(x):return sha_bytes(compact(x))
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail("duplicate_json_key")
        d[k]=v
    return d
def fixed():
    base=pathlib.Path(__file__).resolve().parent
    files={}
    for name,digest in PINS.items():
        p=base/name
        with p.open("rb") as f:b=f.read(32769)
        if len(b)>32768 or sha_bytes(b)!=digest:fail("dependency_pin")
        files[name]=b
    old=types.ModuleType("reviewed_aq14_v3a");old.__file__=str(base/"pinned_revision_audit.py")
    exec(compile(files["pinned_revision_audit.py"],"<reviewed-aq14-v3a>","exec"),old.__dict__)
    return old,old.checker()
def exact(obj,fields,reason,index=None):
    if type(obj) is not dict or set(obj)!=set(fields):fail(reason,index)
def audit(req):
    exact(req,("receipts",),"request_schema")
    items=req["receipts"]
    if type(items) is not list or not 2<=len(items)<=32:fail("receipt_count")
    old,dc=fixed();occ=[];keys={};identity=None;input_bytes={};selected_bytes={}
    for i,x in enumerate(items):
        exact(x,("receipt","local_recorded_at"),"occurrence_schema",i);r=x["receipt"];b=compact(r)
        if len(b)>dc.MAX_BYTES:fail("receipt_limit",i)
        try:checked=dc.check(r)
        except dc.Refusal as e:fail("receipt_refused",i,str(e))
        try:local=dc.instant(x["local_recorded_at"])
        except dc.Refusal:fail("local_timestamp",i)
        if dc.instant(checked["retrieved_at"])>local:fail("retrieval_after_local",i)
        doi=checked["doi"]
        if identity is not None and doi!=identity:fail("doi_mismatch",i)
        identity=doi
        selected={k:checked[k] for k in old.FIELDS};sb=compact(selected)
        input_bytes[i]=b;selected_bytes[i]=sb
        occ.append({"occurrence_index":i,"local_recorded_at":dc.canonical_time(local),
           "claimed_retrieved_at":checked["retrieved_at"],"metadata_version":checked["metadata_version"],
           "canonical_input_sha256":sha_bytes(b),"selected_sha256":sha_bytes(sb),"selected":selected})
        keys.setdefault((checked["retrieved_at"],checked["metadata_version"]),[]).append(i)
    cohorts=[];by_time={}
    for timever,indices in sorted(keys.items()):
        when,version=timever
        states={}; distinct_input=set()
        for i in indices:
            states.setdefault(selected_bytes[i],[]).append(i);distinct_input.add(input_bytes[i])
        state_groups=[]
        # Group by actual canonical bytes, not hash-only identity.
        for sb,group in sorted(states.items(),key=lambda x:(sha_bytes(x[0]),x[0])):
            copies={}
            for i in group:copies.setdefault(input_bytes[i],[]).append(i)
            state_groups.append({"selected_sha256":sha_bytes(sb),"selected":occ[group[0]]["selected"],
                "occurrence_indices":group,"distinct_input_count":len(copies),
                "exact_input_copy_groups":[{"canonical_input_sha256":sha_bytes(b),"occurrence_indices":g}
                    for b,g in sorted(copies.items(),key=lambda x:(sha_bytes(x[0]),x[0]))]})
        alternatives={};hard=[];unknown=[]
        for field in old.FIELDS:
            vs={}
            for i in indices:
                v=occ[i]["selected"][field];vb=compact(v);vs.setdefault(vb,[]).append(i)
            if len(vs)<=1:continue
            alternatives[field]=[{"value":occ[g[0]]["selected"][field],"occurrence_indices":g}
                                  for _,g in sorted(vs.items())]
            if len(set(vs)-{b"null"})>1:hard.append(field)
            if b"null" in vs:unknown.append(field)
        status=("singleton" if len(indices)==1 else "contradictory_selected_state" if hard else
                 "selected_state_divergence_unknown" if len(states)>1 else "consistent_selected_state")
        ci=len(cohorts)
        cohorts.append({"cohort_index":ci,"claimed_retrieved_at":when,"metadata_version":version,
           "occurrence_indices":indices,"distinct_state_count":len(states),"distinct_input_count":len(distinct_input),
           "status":status,"hard_conflict_fields":hard,"unknown_vs_known_fields":unknown,
           "field_alternatives":alternatives,"states":state_groups,"selected_winner":None})
        by_time.setdefault(when,[]).append(ci)
    multi=[{"claimed_retrieved_at":t,"metadata_versions":[cohorts[i]["metadata_version"] for i in cis],"cohort_indices":cis}
           for t,cis in sorted(by_time.items()) if len(cis)>1]
    assert sorted(i for g in cohorts for i in g["occurrence_indices"])==list(range(len(items)))
    return {"schema":"AQ14-V3-B-single-datacite-conflict-cohorts-1","status":"audit_complete",
       "source":"DataCite Public REST API singleton (caller asserted)","doi":identity,"source_commit":PARENT,"source_pins":PINS,
       "linked_dataset_rights":"unknown","transport_authenticated":False,"doi_existence_verified":False,
       "historical_availability_verified":False,"dataset_content_version":"not_collected",
       "occurrences":occ,"cohorts":cohorts,"same_claimed_time_multiple_versions":multi,
       "selected_winner":None,"aq01_handoff":None,
       "scope":"Exact caller-supplied selected-state disagreement only, not source truth; local observation time and receipt multiplicity confer no trust or winner."}
def main():
    try:
        b=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(b)>MAX_BYTES:fail("input_limit")
        obj=json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail("nonfinite"))
        res=audit(obj);code=0
    except Refusal as e:
        res={"error":e.code}
        if e.index is not None:res["occurrence_index"]=e.index
        if e.detail is not None:res["checker_error"]=e.detail
        code=2
    except (OSError,ValueError,TypeError,UnicodeError,OverflowError,KeyError,RecursionError):
        res={"error":"invalid_request"};code=2
    sys.stdout.buffer.write(compact(res)+b"\n");return code
if __name__=="__main__":sys.exit(main())
