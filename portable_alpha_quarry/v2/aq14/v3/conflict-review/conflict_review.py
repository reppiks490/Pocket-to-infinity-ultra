"""Single-source synthetic conflict review overlay; no source-state preference."""
import hashlib,json,pathlib,sys,types
B_SHA="a41d0ace65aa90260dd17085a4f8c01de311a4a7af2af252048bf6620057b1d5"
B_COMMIT="badcae8d5178302906c44517c9d31d3eb1b1cd87"
MAX_BYTES=1048576
class Refusal(ValueError):
    def __init__(self,reason="invalid_request",**details):
        super().__init__(reason);self.details=details
def reject(reason="invalid_request",**details):raise Refusal(reason,**details)
def keys(obj,names):
    if type(obj) is not dict or set(obj)!=set(names):reject()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:reject("duplicate_json_key")
        d[k]=v
    return d
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(x):
    return hashlib.sha256(canonical(x)).hexdigest()
def fixed():
    # One fixed, reviewed exact source (not caller selected). B itself verifies
    # the exact two preceding dependency files before invoking its checker.
    path=pathlib.Path(__file__).with_name("pinned_conflict_audit.py")
    with path.open("rb") as f:raw=f.read(32769)
    if len(raw)>32768 or hashlib.sha256(raw).hexdigest()!=B_SHA:reject("conflict_audit_pin")
    m=types.ModuleType("reviewed_aq14_v3b");m.__file__=str(path)
    exec(compile(raw,"<fixed-reviewed-aq14-v3b>","exec"),m.__dict__)
    return m

def run(req):
    keys(req,("operation","audit_input","annotations"))
    if req["operation"]!="annotate_conflicts":reject()
    inp=req["audit_input"];ann=req["annotations"]
    if type(ann) is not list or len(ann)>32:reject("annotation_count")
    original_input_sha=sha(inp)
    b=fixed()
    try:audit=b.audit(inp)
    except b.Refusal as e:reject("baseline_audit_refused",baseline_error=e.code)
    if audit["schema"]!="AQ14-V3-B-single-datacite-conflict-cohorts-1" or audit["selected_winner"] is not None or audit["aq01_handoff"] is not None:raise RuntimeError("unexpected_baseline")
    audit_sha=sha(audit)
    hard={}
    for i,c in enumerate(audit["cohorts"]):
        if c["cohort_index"]!=i:raise RuntimeError("cohort_identity")
        if c["status"]!="contradictory_selected_state":continue
        states=[]
        for s in c["states"]:
            fingerprint=sha(s["selected"])
            if fingerprint!=s["selected_sha256"]:raise RuntimeError("state_identity")
            states.append(fingerprint)
        if len(states)!=len(set(states)):reject("state_digest_collision")
        hard[i]={"cohort_index":i,"claimed_retrieved_at":c["claimed_retrieved_at"],"metadata_version":c["metadata_version"],
                 "cohort_sha256":sha(c),"state_sha256s":sorted(states),"original_status":c["status"],
                 "hard_conflict_fields":c["hard_conflict_fields"],"unknown_vs_known_fields":c["unknown_vs_known_fields"],
                 "annotation":None,"resolved":False,"selected_winner":None}
    seen=set()
    for x in ann:
        keys(x,("input_set_sha256","audit_sha256","doi","cohort_index","cohort_sha256","state_sha256s","action","note"))
        i=x["cohort_index"]
        if x["input_set_sha256"]!=original_input_sha or x["audit_sha256"]!=audit_sha or x["doi"]!=audit["doi"]:reject("audit_binding_mismatch")
        if type(i) is not int or i not in hard:reject("not_hard_conflict")
        if i in seen:reject("duplicate_annotation")
        seen.add(i);record=hard[i]
        if x["cohort_sha256"]!=record["cohort_sha256"] or x["state_sha256s"]!=record["state_sha256s"]:reject("conflict_identity_mismatch")
        action=x["action"];note=x["note"]
        if type(action) is not str or action not in ("acknowledge","defer","note"):reject("annotation_action")
        if note is None:
            if action=="note":reject("note_required")
        elif type(note) is not str or not 1<=len(note)<=256 or not all(c.isprintable() for c in note) or not note.strip() or len(note.encode("utf-8"))>1024:
            reject("annotation_note")
        record["annotation"]={"action":action,"note":note,"annotation_sha256":sha(x),
                              "meaning":"caller review annotation only; no interpretation or state preference"}
    if sha(inp)!=original_input_sha or sha(audit)!=audit_sha:raise RuntimeError("baseline_mutation")
    return {"schema":"AQ14-V3-C-conflict-review-1","review_source_commit":B_COMMIT,"review_source_sha256":B_SHA,
            "input_set_sha256":original_input_sha,"audit_sha256":audit_sha,"audit":audit,
            "hard_conflict_count":len(hard),"annotated_conflict_count":len(seen),"unannotated_conflict_count":len(hard)-len(seen),
            "reviews":[hard[i] for i in sorted(hard)],"selected_winner":None,"aq01_handoff":None,
            "scope":"single-source synthetic hard-conflict review annotation only; all alternatives and original classifications retained; no truth, rights, authenticity or resolution claim"}

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:reject("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:reject("nonfinite"))
        print(canonical(run(req)).decode("ascii"));return 0
    except Refusal as e:
        print(canonical({"error":str(e),**e.details}).decode("ascii"));return 2
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError):
        print('{"error":"invalid_request"}');return 2
    except RuntimeError:
        print('{"error":"internal_inconsistency"}');return 3
if __name__=="__main__":sys.exit(main())
