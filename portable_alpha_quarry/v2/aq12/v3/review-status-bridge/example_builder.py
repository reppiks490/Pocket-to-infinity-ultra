"""Fixed compatible synthetic example; emits exact AQ01 and AQ12 requests/receipts."""
import copy,json,hashlib,sys
from pathlib import Path
import review_revalidation as aq
import review_staleness as st
def compact(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(x):return hashlib.sha256(compact(x).encode()).hexdigest()
def build(q):
    r=aq.build(q)
    baseline=r["overlay"]["baseline"]
    raw=compact(baseline)+"\n";sha=hashlib.sha256(raw.encode()).hexdigest()
    evidence={"id":"dossier","type":"aq01-revision","source_commit":"bb022d24b3bb1eccf4b39a7ec82547446bf6cc64","receipt_json":raw,"sha256":sha}
    ref={"evidence_id":"dossier","type":"aq01-revision","sha256":sha}
    old=[];new=[];reviews=[];associations=[]
    s={x["id"]:x for x in q["source"]["claims"]};t={x["id"]:x for x in q["target"]["claims"]}
    for cid in ("C","D"):
        c=cid.lower()
        a={"id":c,"statement":s[cid]["statement"],"references":[copy.deepcopy(ref)]}
        b={"id":c,"statement":t[cid]["statement"],"references":[copy.deepcopy(ref)]}
        old.append(a);new.append(b);reviews.append({"claim_id":c,"claim_sha256":digest(a),"reference_index":0,"reference_sha256":digest(ref),"evidence_sha256":sha,"disposition":"acknowledged"})
        for identity in t[cid]["references"]:
            associations.append({"manual_claim_id":c,"manual_claim_sha256":digest(b),"manual_reference_index":0,
                 "evidence_id":"dossier","evidence_sha256":sha,"aq01_claim_id":cid,"identity":identity,"target_edition_sha256":r["target_sha256"]})
    new.append({"id":"unmapped","statement":"Separate synthetic assertion", "references":[copy.deepcopy(ref)]})
    m={"schema":"AQ12-V3-B-review-staleness-1","old":{"title":"Old manual","evidence":[copy.deepcopy(evidence)],"claims":old},
       "new":{"title":"Current manual","evidence":[copy.deepcopy(evidence)],"claims":new},"reviews":reviews}
    mr=st.report(m)
    return {"schema":"AQ12-V3-C-review-status-bridge-1","aq01_request":q,"aq01_receipt":r,
            "manual_request":m,"manual_receipt":mr,"associations":associations}
def main():
    q=json.loads(Path(__file__).with_name("example-source-review.json").read_text())
    print(compact(build(q)))
if __name__=="__main__":main()
