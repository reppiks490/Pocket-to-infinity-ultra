"""Reusable registry importer. Exact identities, distinct records, no automatic capability grants.
A supported execution mapping must be created by a trusted host; catalog text is never executed.
"""
from pocket_executor import Refused, digest
import json, argparse
def classify(records, bindings, receipts=()):
    if not isinstance(records,list) or not isinstance(bindings,dict):raise Refused("invalid inventory")
    by={}
    for record in records:
        if not isinstance(record,dict) or not isinstance(record.get("name"),str) or not record["name"]:raise Refused("missing exact record name")
        name=record["name"]
        if name in by and digest(by[name])!=digest(record):raise Refused("conflicting duplicate catalog identity")
        by[name]=record
    verified=set()
    for x in receipts:
        if x.get("status")=="EXECUTED" and x.get("evidence_grade") in ("observed_public_read","local_compute","observed_native_connector") and isinstance(x.get("result_sha256"),str) and len(x["result_sha256"])==64 and not x.get("fixture"):
            verified.add((x.get("catalog_name"),x.get("catalog_digest"),x.get("binding_digest")))
    rows=[]
    for name,r in sorted(by.items()):
        b=bindings.get(name)
        status="DISCOVERY_ONLY"
        reason="No reviewed provider binding"
        if b:
            if b.get("catalog_digest")!=digest(r):status="STALE_BINDING";reason="Catalog identity changed"
            elif b.get("state")!="APPROVED_READ_ONLY":status="NEEDS_REVIEW";reason="Role, cost or privilege not approved"
            else:
                status="BOUND_UNVERIFIED";reason="No matching successful receipt"
                if (name,digest(r),digest(b)) in verified:status="EXECUTED_VERIFIED";reason="Exact binding and observed receipt match"
        rows.append({"name":name,"catalog_digest":digest(r),"binding":b.get("route") if b else None,"status":status,"reason":reason})
    counts={}
    for row in rows:counts[row["status"]]=counts.get(row["status"],0)+1
    return {"total":len(rows),"counts":counts,"records":rows}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("catalog");p.add_argument("--bindings");p.add_argument("--receipts");a=p.parse_args()
    def load(path,default):return json.load(open(path)) if path else default
    r=load(a.catalog,[])
    if isinstance(r,dict): r=r.get("tools",r.get("records",[]))
    print(json.dumps(classify(r,load(a.bindings,{}),load(a.receipts,[])),indent=2))
