"""Fixed read-only synthetic inventory exception dossiers; no external edits."""
import copy,hashlib,json,re,sys
from decimal import Decimal,localcontext
from controls import reconcile,typed_key
from quantity_identity import audit,label
from scenario import model
MAX_BYTES=262144
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")

def reject(_=None):raise ValueError("invalid_request")
def keys(obj,names):
    if type(obj) is not dict or set(obj)!=set(names):reject()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:reject()
        d[k]=v
    return d
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def sha(v):return hashlib.sha256(canonical(v).encode("ascii")).hexdigest()
def group(k,u):
    if type(k) is not list or len(k)>7:reject()
    return typed_key(k),label(u)
def fixed(v,s):
    return format(v.copy_abs() if v==0 else v,"."+str(s)+"f")

def link_check(link,inventory,controls):
    if link is None:return None
    keys(link,("receipt","scenario","key","unit","component"))
    receipt=link["receipt"]
    keys(receipt,("assumptions","rows","scenario_count","cost_unit"))
    actual=model(receipt["assumptions"])
    if canonical(actual)!=canonical(receipt):reject()
    i=link["scenario"];component=link["component"]
    if type(i) is not int or not 1<=i<=len(actual["rows"]) or component not in ("variable_cost_cents","total_cost_cents"):reject()
    if inventory["amount_scale"]!=0 or inventory["value_unit"]!="cents":reject()
    k=group(link["key"],link["unit"])
    cc=[c for c in controls if group(c["key"],c["unit"])==k]
    cents=actual["rows"][i-1][component]
    if len(cc)!=1 or Decimal(cc[0]["total"])!=Decimal(cents):reject()
    return {"receipt_sha256":sha(receipt),"scenario":i,"component":component,"key":link["key"],
            "unit":link["unit"],"declared_control_cents":cents,
            "meaning":"model_receipt_matches_declared_control_only"}

def report(base):
    keys(base,("inventory","controls","round_at","aq10_link"))
    inventory=base["inventory"];cc=base["controls"]
    identity=audit(inventory)
    rows=inventory["rows"];scale=inventory["amount_scale"]
    if type(cc) is not list or len(cc)>512:reject()
    control_rows=[];source=[]
    for c in cc:
        keys(c,("key","unit","total"));group(c["key"],c["unit"])
        control_rows.append({"key":c["key"]+[c["unit"]],"total":c["total"]})
    for r in rows:
        group(r["key"],r["unit"])
        source.append({"key":r["key"]+[r["unit"]],"amount":r["amount"]})
    totals=reconcile({"source":source,"controls":control_rows,"scale":scale,
                      "rounding":inventory["rounding"],"round_at":base["round_at"]})
    identity_groups={group(g["key"],g["unit"]):g for g in identity["groups"]}
    contrib=[]
    for c in totals["groups"]:
        k,u=c["key"][:-1],c["key"][-1]
        g=identity_groups.get(group(k,u))
        if g is not None and c["actual"]!=g["declared_amount_total"]:raise RuntimeError("internal_conservation")
        contrib.append({"key":k,"unit":u,"source_indices":c["source_indices"],"control_indices":[v["index"] for v in c["controls"]],
                        "declared_amount_total":c["actual"],"expected_product_per_row_total":g["expected_amount_total"] if g else None,
                        "rounded_aggregate_product":g["rounded_aggregate_product"] if g else None,
                        "rounding_scope_delta":g["rounding_scope_delta"] if g else None,
                        "row_identity_delta":g["amount_delta"] if g else None,"row_mismatch_indices":g["mismatch_indices"] if g else [],
                        "control_delta":c["delta"],"control_issues":c["issues"],"control_status":c["status"]})
    link=link_check(base["aq10_link"],inventory,cc)
    return {"status":"balanced" if identity["status"]==totals["status"]=="pass" else "review_required",
            "group_contributions":contrib,"row_sha256":[sha(r) for r in rows],"identity":identity,"controls":totals,
            "aq10_link":link,"meaning":"synthetic_read_only_reconciliation_not_accounting_action"}

def run(req):
    keys(req,("baseline","scenarios"))
    base=req["baseline"];baseline=report(base);basehash=sha(base)
    inventory=base["inventory"];rows=inventory["rows"];scale=inventory["amount_scale"]
    scenarios=req["scenarios"]
    if type(scenarios) is not list or len(scenarios)>8:reject()
    identifiers=set();out=[]
    for s in scenarios:
        keys(s,("id","baseline_sha256","adjustments"))
        sid=s["id"];changes=s["adjustments"]
        if type(sid) is not str or not ID.fullmatch(sid) or sid in identifiers or s["baseline_sha256"]!=basehash:reject()
        identifiers.add(sid)
        if type(changes) is not list or not 1<=len(changes)<=len(rows):reject()
        altered=copy.deepcopy(base);used=set();by_group={}
        for ch in changes:
            keys(ch,("index","original_row_sha256","original_amount","new_amount"))
            i=ch["index"]
            if type(i) is not int or not 0<=i<len(rows) or i in used:reject()
            used.add(i);original=rows[i]
            if ch["original_row_sha256"]!=sha(original) or ch["original_amount"]!=original["amount"] or type(ch["new_amount"]) is not str:reject()
            altered["inventory"]["rows"][i]["amount"]=ch["new_amount"]
            k=group(original["key"],original["unit"]);by_group.setdefault(k,[]).append(i)
        checked=report(altered)
        initial={group(x["key"],x["unit"]):x for x in baseline["group_contributions"]}
        updated={group(x["key"],x["unit"]):x for x in checked["group_contributions"]}
        effects=[]
        with localcontext() as ctx:
            ctx.prec=40
            for k,indices in by_group.items():
                before,after=initial[k],updated[k]
                change=sum((Decimal(altered["inventory"]["rows"][i]["amount"])-Decimal(rows[i]["amount"]) for i in indices),Decimal(0))
                observed=Decimal(after["declared_amount_total"])-Decimal(before["declared_amount_total"])
                if change!=observed:raise RuntimeError("internal_conservation")
                effects.append({"key":before["key"],"unit":before["unit"],"adjusted_indices":indices,
                                "net_amount_change":fixed(change,scale),"before_declared_amount_total":before["declared_amount_total"],
                                "after_declared_amount_total":after["declared_amount_total"],"before_control_delta":before["control_delta"],
                                "after_control_delta":after["control_delta"],"before_row_mismatch_indices":before["row_mismatch_indices"],
                                "after_row_mismatch_indices":after["row_mismatch_indices"],"conserved":True})
        out.append({"id":sid,"hypothetical_sha256":sha(altered),"effects":effects,"report":checked,
                    "status_transition":[baseline["status"],checked["status"]],"applied":False})
    if sha(base)!=basehash:raise RuntimeError("baseline_mutation")
    return {"schema":"aq11.exception-dossier.v1","baseline_sha256":basehash,"baseline":baseline,"scenarios":out}

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:reject()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
        print(canonical(run(req)));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError):
        print('{"error":"invalid_request"}');return 2
    except RuntimeError:
        print('{"error":"internal_inconsistency"}');return 3
if __name__=="__main__":sys.exit(main())
