"""Fixed two-cohort locked policy alternative synthetic loss reweighting only."""
import json,sys,re
from fractions import Fraction as F
from decimal import Decimal
import heldout_pinned as heldout
MAX=4*1024*1024
class Refusal(ValueError):pass
def need(ok,code):
    if not ok:raise Refusal(code)
def keys(v,k,code):need(type(v) is dict and set(v)==set(k.split()),code)
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate_json_key");d[k]=v
    return d
def identifier(x,err):
    need(type(x) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}",x),err);return x
def weights(x):
    keys(x,"false_positive false_negative abstain","loss_schema")
    return {k:heldout.exact(v,"loss",10**9) for k,v in x.items()}
def decompose(m,w):
    n=m["count"]
    counts={"false_positive":m["fp"],"false_negative":m["fn"],"abstain":m["abstain_event0"]+m["abstain_event1"]}
    terms={}
    for k,c in counts.items():
        v=w[k]*c;terms[k]={"count":c,"weight":str(w[k]),"total":str(v),"mean":str(v/n)}
    total=sum(F(x["total"]) for x in terms.values())
    need(sum(F(x["mean"]) for x in terms.values())==total/n,"decomposition_identity")
    return {"count":n,"terms":terms,"total_loss":str(total),"mean_loss":str(total/n)}
def delta(a,b):
    d={k:str(F(b["terms"][k]["mean"])-F(a["terms"][k]["mean"])) for k in a["terms"]}
    total=F(b["mean_loss"])-F(a["mean_loss"]);need(sum(F(x) for x in d.values())==total,"delta_identity")
    return {"mean_loss":str(total),"mean_contributions":d}
def limits(values):
    lo=min(values.values());hi=max(values.values())
    return {"minimum":str(lo),"maximum":str(hi),"minimum_profile_ids":sorted(k for k,v in values.items() if v==lo),
           "maximum_profile_ids":sorted(k for k,v in values.items() if v==hi)}
def evaluate(q):
    keys(q,"schema loss_unit heldout_request profiles","request_schema")
    need(q["schema"]=="aq07-locked-loss-profiles-v1","request_schema")
    unit=identifier(q["loss_unit"],"loss_unit")
    raw=q["profiles"];need(type(raw) is list and 2<=len(raw)<=16,"profile_count")
    ps={}
    for p in raw:
        keys(p,"id loss_unit loss","profile_schema");n=identifier(p["id"],"profile_id")
        need(n not in ps,"duplicate_profile_id");need(p["loss_unit"]==unit,"loss_unit_mismatch")
        ps[n]=weights(p["loss"])
    # Exact pinned original one selection + one fixed holdout evaluation under
    # original weights. Alternative profiles never reach this selector.
    locked=heldout.evaluate(q["heldout_request"])
    a,b=locked["selection_metrics"],locked["holdout_metrics"]
    original={k:F(v) for k,v in locked["policy_lock"]["loss"].items()}
    aa,bb=decompose(a,original),decompose(b,original)
    need(aa["total_loss"]==a["total_loss"] and bb["total_loss"]==b["total_loss"],"original_loss_identity")
    results=[]
    for name,w in sorted(ps.items()):
        A,B=decompose(a,w),decompose(b,w)
        results.append({"id":name,"loss_unit":unit,"selection":A,"holdout":B,"holdout_minus_selection":delta(A,B)})
    return {"schema":"aq07-locked-loss-profiles-result-v1","scope":"synthetic_retrospective_locked_policy_finite_profiles_only",
        "loss_unit":unit,"locked_receipt":locked,"locked_policy_selection_invocations":1,"alternative_policy_selections":0,
        "original":{"selection":aa,"holdout":bb,"holdout_minus_selection":delta(aa,bb)},
        "profiles":results,"finite_profile_ranges":{
           "selection_mean_loss":limits({r["id"]:F(r["selection"]["mean_loss"]) for r in results}),
           "holdout_mean_loss":limits({r["id"]:F(r["holdout"]["mean_loss"]) for r in results}),
           "holdout_minus_selection_mean_loss":limits({r["id"]:F(r["holdout_minus_selection"]["mean_loss"]) for r in results})},
        "limitations":"Caller declares a common synthetic loss unit. Finite profile ranges describe only supplied weights, not confidence bounds or unknown costs; no policy ranking, alternative threshold optimization, future performance or real applications."}
def main():
    def emit(v,rc):print(json.dumps(v,sort_keys=True,separators=(",",":")));return rc
    b=sys.stdin.buffer.read(MAX+1)
    if len(b)>MAX:return emit({"error":"input_limit"},2)
    try:
        q=json.loads(b.decode("utf8"),parse_float=Decimal,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite")),object_pairs_hook=unique)
        return emit(evaluate(q),0)
    except (Refusal,heldout.Refusal) as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
