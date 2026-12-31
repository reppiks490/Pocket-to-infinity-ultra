"""AQ12 V3-C exact current evidence review-status bridge; no review carry."""
import copy,hashlib,json,sys
from pathlib import Path
import review_revalidation as aq
import review_staleness as st
import manual_pinned
MAX=2*1024*1024
PINS={"review_revalidation.py":"958ab9b3ed66f6c9af2ccd16ab375258cee6cbf94afa2d94b82cf878d7dc7faa",
      "review_staleness.py":"98a53a248df4765e72418684406c09f3678dc9bddfcab72ccf9090ca3f9caa01",
      "manual_pinned.py":"043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53"}
class Refusal(ValueError):pass
def need(ok,msg):
    if not ok:raise Refusal(msg)
def keys(v,k,code):need(type(v) is dict and set(v)==set(k.split()),code)
def unique(items):
    d={}
    for k,v in items:need(k not in d,"duplicate_json_key");d[k]=v
    return d
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def identity(x):
    keys(x,"scheme value","association_identity")
    need(x["scheme"] in ("local","doi") and type(x["value"]) is str,"association_identity")
    return x["scheme"],x["value"]
def verify_pins():
    for name,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()==h,"pinned_source_mismatch")
def report(q):
    verify_pins()
    keys(q,"schema aq01_request aq01_receipt manual_request manual_receipt associations","request_schema")
    need(q["schema"]=="AQ12-V3-C-review-status-bridge-1","request_schema")
    arr=q["associations"];need(type(arr) is list and 1<=len(arr)<=40,"association_limit")
    try:a=aq.build(q["aq01_request"])
    except (ValueError,TypeError,KeyError,IndexError,RecursionError):raise Refusal("aq01_request_invalid")
    need(canonical(a)==canonical(q["aq01_receipt"]),"aq01_receipt_mismatch")
    try:b=st.report(q["manual_request"])
    except (ValueError,TypeError,KeyError,IndexError,RecursionError,OSError):raise Refusal("manual_request_invalid")
    need(canonical(b)==canonical(q["manual_receipt"]),"manual_receipt_mismatch")
    baseline=a["overlay"]["baseline"];target=baseline["editions"]["after"];target_sha=a["target_sha256"]
    need(target["input_sha256"]==target_sha and a["counts"]["automatic_transfers"]==0 and b["automatic_review_migration"] is False,"no_automatic_transfer")
    tc={x["id"]:x for x in target["claims"]};new=q["manual_request"]["new"];mc={x["id"]:x for x in new["claims"]}
    evidence={x["id"]:x for x in new["evidence"]};byref={(x["claim_id"],x["reference_index"]):x for x in b["reference_ledger"]}
    assessments={(x["claim_id"],identity(x["identity"])):x for x in a["revalidation"]}
    fresh={(x["claim_id"],identity(x["identity"])):x for x in a["overlay"]["overlays"] if x["edition"]=="after"}
    used=set();bound=set();rows=[]
    for x in arr:
        keys(x,"manual_claim_id manual_claim_sha256 manual_reference_index evidence_id evidence_sha256 aq01_claim_id identity target_edition_sha256","association_schema")
        need(x["target_edition_sha256"]==target_sha,"target_edition_mismatch")
        cid=x["manual_claim_id"];i=x["manual_reference_index"];need(type(cid) is str and type(i) is int and i>=0 and cid in mc,"manual_claim_absent")
        claim=mc[cid];need(digest(claim)==x["manual_claim_sha256"],"manual_claim_digest_mismatch")
        mr=byref.get((cid,i));eid=x["evidence_id"];need(type(eid) is str and mr is not None and mr["current_evidence_id"]==eid and mr["current_link_status"]=="linked_exact_receipt","manual_evidence_binding_mismatch")
        ev=evidence.get(eid);need(ev is not None and ev["type"]=="aq01-revision" and ev["sha256"]==x["evidence_sha256"]==mr["current_expected_sha256"]==mr["current_actual_sha256"],"manual_evidence_binding_mismatch")
        raw=ev["receipt_json"].encode("utf8")
        need(hashlib.sha256(raw).hexdigest()==x["evidence_sha256"],"manual_evidence_binding_mismatch")
        need(canonical(json.loads(raw,object_pairs_hook=unique))==canonical(baseline),"revision_baseline_mismatch")
        aid=x["aq01_claim_id"];need(type(aid) is str and aid in tc,"target_claim_absent")
        ac=tc[aid];need(claim["statement"]==ac["statement"],"claim_statement_mismatch")
        ik=identity(x["identity"]);refs=[r for r in ac["references"] if identity(r["identity"])==ik]
        need(bool(refs),"target_identity_absent")
        key=(cid,i,aid,ik);need(key not in used,"duplicate_association");used.add(key);bound.add((cid,i))
        ar=assessments.get((aid,ik));fr=fresh.get((aid,ik));status="current_unreviewed"
        if ar is not None:
            need(ar["historical_review_is_stale"] is True and ar["automatic_transfer"] is False and ar["target_edition_sha256"]==target_sha and ar["target_structural_status"]==refs[0]["status"],"assessment_binding")
            if ar["fresh_review_recorded"]:
                need(fr is not None and fr["review_sha256"]==ar["fresh_review_sha256"] and fr["edition_sha256"]==target_sha and fr["structural_status_after"]==refs[0]["status"],"fresh_review_binding")
                status="explicit_fresh_target_review"
            else:
                need(fr is None,"unrecorded_fresh_review");status="historical_stale_no_fresh_review"
        else:need(fr is None,"unrecorded_fresh_review")
        rows.append({"manual_claim_id":cid,"manual_reference_index":i,"manual_claim_sha256":x["manual_claim_sha256"],"evidence_id":eid,"evidence_sha256":x["evidence_sha256"],
              "manual_review_state":mr["review_state"],"manual_review_reasons":mr["reasons"],"aq01_claim_id":aid,"identity":x["identity"],"target_edition_sha256":target_sha,
              "target_reference_indices":[r["index"] for r in refs],"target_structural_status":refs[0]["status"],"aq01_current_review_status":status,
              "historical_aq01_review_stale":ar is not None,"historical_review_sha256":ar["historical_review_sha256"] if ar else None,
              "historical_revalidation_status":ar["status"] if ar else None,"fresh_review_sha256":fr["review_sha256"] if fr else None,
              "fresh_disposition":fr["disposition"] if fr else None,"automatic_transfer":False})
    rows.sort(key=lambda r:(r["manual_claim_id"],r["manual_reference_index"],r["aq01_claim_id"],identity(r["identity"])))
    unassociated=[{"claim_id":k[0],"reference_index":k[1]} for k,v in sorted(byref.items()) if v["current_evidence_id"] is not None and k not in bound]
    base=copy.deepcopy(b["review_manual_input"]);assertion="An explicit AQ01 fresh review is a target-bound read-only disposition, not current manual approval, evidence support, source truth or permission. Historical manual review state remains unchanged. No review migration or automatic resolution."
    def para(t):return {"type":"paragraph","text":t}
    base["sections"].append({"id":"review-status-bridge","title":"Explicit review-status bridge","level":1,"blocks":[para(assertion),para("Unassociated current manual references: "+str(len(unassociated)))]})
    for i,r in enumerate(rows,1):
        note=f"AQ01 target claim {r['aq01_claim_id']}, identity {canonical(r['identity'])}; structural status {r['target_structural_status']}; current review status {r['aq01_current_review_status']}."
        manual=f"Manual claim {r['manual_claim_id']} reference {r['manual_reference_index']}; existing manual review state {r['manual_review_state']}."
        historical=f"Historical AQ01 review SHA {r['historical_review_sha256']} (stale={r['historical_aq01_review_stale']}); fresh explicit review SHA {r['fresh_review_sha256']}."
        base["sections"].append({"id":"review-bridge-"+str(i),"title":"Association "+str(i),"level":2,"blocks":[para(manual),para(note),para(historical),{"type":"reference","target":"e-"+r["evidence_id"],"label":"Current exact evidence "+r["evidence_id"]+" SHA-256 "+r["evidence_sha256"]}]})
    out=manual_pinned.compile_manual(base);prev=b["review_manual"]["counts"]
    need(out["counts"]["broken"]==prev["broken"] and out["counts"]["resolved"]==prev["resolved"]+len(rows),"reference_conservation")
    counts={k:sum(r["aq01_current_review_status"]==k for r in rows) for k in ("explicit_fresh_target_review","historical_stale_no_fresh_review","current_unreviewed")}
    return {"schema":"AQ12-V3-C-review-status-bridge-receipt-1","scope":assertion,"automatic_review_migration":False,
          "aq01_receipt_sha256":digest(a),"manual_receipt_sha256":digest(b),"target_edition_sha256":target_sha,
          "associations":rows,"unassociated_current_manual_references":unassociated,"summary":counts,
          "bridge_manual_input":base,"bridge_manual":out}
def main():
    def emit(r,rc):print(canonical(r));return rc
    b=sys.stdin.buffer.read(MAX+1)
    if len(b)>MAX:return emit({"error":"input_limit"},2)
    try:
        q=json.loads(b.decode("utf8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite")))
        return emit(report(q),0)
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,ArithmeticError,RecursionError,OSError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
