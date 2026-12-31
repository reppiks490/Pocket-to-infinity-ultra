"""AQ12 V3-B: read-only explicit baseline review staleness and exact evidence relabel preview."""
import hashlib,json,sys
from pathlib import Path
PINS={"audit_manual.py":"715d7880a6451c664bea8adcd88db15f274cfba17555a8b0a5b4fe673091f857",
      "manual_pinned.py":"043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53",
      "migration_pinned.py":"3b01046fd134a7321249cc0d5dec7248fd4e0728f460f306f5d2b3ddcb13a0dd",
      "reference_repair.py":"8dd2f6540e9d5288fe5dc7f77413f578df6d9fced3a4a290cade88eb0a29fdac"}
MAX_BYTES=2*1024*1024
class Refusal(ValueError):pass
def need(x,code):
    if not x:raise Refusal(code)
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate_json_key");d[k]=v
    return d
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def verify_pins():
    for n,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest()==h,"pinned_source_mismatch")
def fields(x,k):need(isinstance(x,dict) and set(x)==set(k),"request_schema")
def valid(e):return e is not None and e["status"]=="valid_projection"
def linked(r):return r is not None and r["status"]=="linked_exact_receipt"
def report(req):
    verify_pins()
    import audit_manual as base
    import manual_pinned
    fields(req,("schema","old","new","reviews"));need(req["schema"]=="AQ12-V3-B-review-staleness-1","request_schema")
    reviews=req["reviews"];need(isinstance(reviews,list) and len(reviews)<=160,"review_limit")
    underlying=base.report({"schema":"AQ12-V3-A-audit-manual-1","old":req["old"],"new":req["new"],"apply":False,"mappings":[]})
    need(underlying["repair"] is None,"no_automatic_repair")
    old,new=underlying["old"],underlying["new_before_repair"]
    oe={x["id"]:x for x in old["evidence"]};ne={x["id"]:x for x in new["evidence"]}
    oc={c["id"]:c for c in req["old"]["claims"]};nc={c["id"]:c for c in req["new"]["claims"]}
    oldrefs={(r["claim_id"],r["index"]):r for r in old["references"]};newrefs={(r["claim_id"],r["index"]):r for r in new["references"]}
    def exact_identity(a,b):return valid(a) and valid(b) and (a["type"],a["actual_sha256"])==(b["type"],b["actual_sha256"])
    reviewed={}
    for r in reviews:
        fields(r,("claim_id","claim_sha256","reference_index","reference_sha256","evidence_sha256","disposition"))
        cid,i=r["claim_id"],r["reference_index"];need(isinstance(cid,str) and type(i) is int and i>=0,"stale_baseline_review")
        k=(cid,i);need(k not in reviewed,"duplicate_review")
        c=oc.get(cid);ref=oldrefs.get(k)
        need(c is not None and linked(ref) and i<len(c["references"]),"stale_baseline_review")
        need(r["claim_sha256"]==digest(c) and r["reference_sha256"]==digest(c["references"][i]) and r["evidence_sha256"]==ref["expected_sha256"],"stale_baseline_review")
        need(r["disposition"] in ("acknowledged","needs_followup"),"review_disposition")
        reviewed[k]=r
    evidence=[]
    for eid in sorted(set(oe)|set(ne)):
        a,b=oe.get(eid),ne.get(eid)
        candidates=sorted(k for k,v in ne.items() if k not in oe and exact_identity(a,v)) if a is not None and b is None else []
        change="introduced" if a is None else "removed" if b is None else "unchanged_exact_receipt" if exact_identity(a,b) else "changed_digest_or_invalid"
        evidence.append({"evidence_id":eid,"change":change,"before_status":a["status"] if a else None,"after_status":b["status"] if b else None,
          "before_sha256":a["actual_sha256"] if a else None,"after_sha256":b["actual_sha256"] if b else None,
          "projection_changed":a["projection"]!=b["projection"] if a and b else None,
          "identical_relabel_candidates":candidates,"chosen_replacement":None})
    claims=[];ledger=[]
    for cid in sorted(set(oc)|set(nc)):
        a,b=oc.get(cid),nc.get(cid);oldsha=digest(a) if a else None;newsha=digest(b) if b else None
        claim_state="introduced" if a is None else "removed" if b is None else "unchanged" if oldsha==newsha else "changed"
        local=[]
        for i in range(max(len(a["references"]) if a else 0,len(b["references"]) if b else 0)):
            k=(cid,i);x=oldrefs.get(k);y=newrefs.get(k)
            old_ref=a["references"][i] if x else None;new_ref=b["references"][i] if y else None
            ex=oe.get(x["original_id"]) if x else None;ey=ne.get(y["original_id"]) if y else None
            reasons=[]
            if x is None:change="introduced_reference"
            elif y is None:change="removed_reference"
            elif x["original_id"]==y["original_id"] and ex is not None and ey is not None and ex["actual_sha256"]!=ey["actual_sha256"]:
                change="same_id_digest_changed"
            elif x["original_id"]!=y["original_id"] and x["original_id"] not in ne and y["original_id"] not in oe and exact_identity(ex,ey) and linked(x) and linked(y):
                change="identical_receipt_relabel"
            elif old_ref==new_ref and exact_identity(ex,ey) and linked(x) and linked(y):
                change="exact_binding_unchanged"
            else:change="different_or_unresolved_binding"
            review=reviewed.get(k)
            if review is None:state="unreviewed" if y else "historical_unreviewed"
            elif y is None:state="historical_removed";reasons.append("reference_removed")
            elif oldsha==newsha and change=="exact_binding_unchanged" and linked(y):
                state="previous_exact_acknowledgement" if review["disposition"]=="acknowledged" else "previous_exact_followup"
            else:
                state="requires_rereview"
                if oldsha!=newsha:reasons.append("claim_digest_changed")
                if change!="exact_binding_unchanged":reasons.append(change)
                if not linked(y):reasons.append("current_link_unresolved")
            item={"claim_id":cid,"reference_index":i,"binding_change":change,"review_state":state,"reasons":reasons,
                  "baseline_review":review,"before_evidence_id":x["original_id"] if x else None,"current_evidence_id":y["original_id"] if y else None,
                  "baseline_link_status":x["status"] if x else None,"current_link_status":y["status"] if y else None,
                  "baseline_expected_sha256":x["expected_sha256"] if x else None,"current_expected_sha256":y["expected_sha256"] if y else None,
                  "current_actual_sha256":ey["actual_sha256"] if ey else None}
            ledger.append(item);local.append(item)
        claims.append({"claim_id":cid,"claim_change":claim_state,"baseline_claim_sha256":oldsha,"current_claim_sha256":newsha,
                       "current_requires_rereview":any(r["review_state"]=="requires_rereview" for r in local),
                       "current_unreviewed":any(r["review_state"]=="unreviewed" for r in local)})
    def para(text):return {"type":"paragraph","text":text}
    disclosure="Synthetic review staleness only. Exact prior acknowledgement is historical, not a new approval, evidence support, authenticity, rights or factual inference. No automatic repair, review migration, or alias selection."
    sections=[{"id":"overview","title":"Review staleness scope","level":1,"blocks":[para(disclosure)]}]
    for c in claims:
        cid=c["claim_id"];current=nc.get(cid);blocks=[para("Claim state: "+c["claim_change"])]
        if current:blocks.append(para(current["statement"]))
        for row in ledger:
            if row["claim_id"]!=cid:continue
            i=row["reference_index"];status=row["review_state"];change=row["binding_change"]
            reason=", ".join(row["reasons"]) if row["reasons"] else "none"
            blocks.append(para(f"Reference ordinal {i}: {change}; {status}; required review reasons: {reason}."))
            if row["current_evidence_id"] is not None:
                nr=newrefs[(cid,i)];blocks.append({"type":"reference","label":"Current expected evidence "+nr["original_id"]+" SHA-256 "+nr["expected_sha256"],"target":nr["target"]})
        sections.append({"id":"c-"+cid,"title":"Claim "+cid,"level":2,"blocks":blocks})
    for rec in new["evidence"]:
        cid=rec["id"]
        if valid(rec):
            sections.append({"id":"e-"+cid,"title":"Evidence "+cid,"level":2,"blocks":[para("Exact receipt SHA-256 "+rec["actual_sha256"]),para("Validated "+rec["type"]+" projection only; no factual support claim.") ]})
        else:
            sections.append({"id":"i-"+cid,"title":"Invalid evidence "+cid,"level":2,"blocks":[para("Invalid projection: "+rec["reason"])]})
    manual_input={"title":"Evidence review staleness","sections":sections};compiled=manual_pinned.compile_manual(manual_input)
    need(compiled["counts"]["broken"]==sum(r["current_evidence_id"] is not None and r["current_link_status"]!="linked_exact_receipt" for r in ledger),"reference_conservation")
    return {"schema":"AQ12-V3-B-review-staleness-receipt-1","scope":disclosure,"automatic_review_migration":False,
      "evidence_ledger":evidence,"claims":claims,"reference_ledger":ledger,"underlying_manual":underlying,"review_manual_input":manual_input,"review_manual":compiled,
      "summary":{"baseline_review_count":len(reviewed),"current_requires_rereview":sum(r["review_state"]=="requires_rereview" for r in ledger),
                 "current_previous_exact_acknowledgements":sum(r["review_state"]=="previous_exact_acknowledgement" for r in ledger),
                 "current_previous_exact_followups":sum(r["review_state"]=="previous_exact_followup" for r in ledger),
                 "current_unreviewed":sum(r["review_state"]=="unreviewed" for r in ledger),"historical_removed":sum(r["review_state"]=="historical_removed" for r in ledger)},
      "pins":PINS}
def main():
    try:
        data=sys.stdin.buffer.read(MAX_BYTES+1);need(len(data)<=MAX_BYTES,"input_limit")
        result=report(json.loads(data.decode(),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite"))));rc=0
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,UnicodeError,OSError) as e:
        result={"error":str(e) if type(e).__name__=="Refusal" else "invalid_request"};rc=2
    print(json.dumps(result,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False));return rc
if __name__=="__main__":sys.exit(main())
