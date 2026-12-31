"""Paired binary Brier attribution with pinned AQ07-V2 calibration."""
import json,sys,hashlib,pathlib,types
from decimal import Decimal,InvalidOperation
from fractions import Fraction as F
DEP_SHA="f45bc4a3cccbf4b2404878cdfa5f1ec0d93e02b54f96c5dad9bddfa2f9779890"
DEP_HEAD="e5311b644ec430720103e65eaeaf7ee0f9062f86"
MAX_BYTES=2*1024*1024
class Refusal(ValueError):pass
def refuse(c):raise Refusal(c)
def load_dependency():
    try:
        raw=CALIBRATION_BYTES if "CALIBRATION_BYTES" in globals() else pathlib.Path(__file__).with_name("calibration_pinned.py").read_bytes()
    except OSError:refuse("dependency_missing")
    if hashlib.sha256(raw).hexdigest()!=DEP_SHA:refuse("dependency_pin_mismatch")
    m=types.ModuleType("aq07_pinned")
    exec(compile(raw,"calibration_pinned.py","exec"),m.__dict__)
    return m
def rational(x):return str(x.numerator) if x.denominator==1 else f"{x.numerator}/{x.denominator}"
def signed_attribution(candidate,baseline):
    c,b=candidate,baseline
    raw=F(c["raw_brier"])-F(b["raw_brier"])
    rel=F(c["reliability"])-F(b["reliability"])
    negres=F(b["resolution"])-F(c["resolution"])
    unc=F(c["uncertainty"])-F(b["uncertainty"])
    residual=F(c["residual"])-F(b["residual"])
    if unc!=0 or raw!=rel+negres+unc+residual:refuse("attribution_identity_failure")
    return {"raw_candidate_minus_baseline":rational(raw),"reliability_change":rational(rel),
            "negative_resolution_change":rational(negres),"uncertainty_change":rational(unc),
            "residual_change":rational(residual),"identity_exact":True}
def evaluate_pair(req,dep):
    if not isinstance(req,dict) or set(req)!={"edges","empty_bins","observations"}:refuse("request_schema")
    rows=req["observations"]
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:refuse("row_count")
    crows=[];brows=[];deltas=[];candidate_loss=F();baseline_loss=F()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"candidate","baseline","event"}:refuse("paired_observation_schema")
        y=row["event"]
        if type(y) is not int or y not in (0,1):refuse("event_invalid")
        for side in ("candidate","baseline"):
            try:p=dep.probability(row[side])
            except dep.Refusal as e:refuse(side+":"+str(e))
            if side=="candidate":cp=p
            else:bp=p
        c_loss=(cp-y)**2;b_loss=(bp-y)**2
        candidate_loss+=c_loss;baseline_loss+=b_loss
        deltas.append(c_loss-b_loss)
        crows.append({"probability":row["candidate"],"event":y})
        brows.append({"probability":row["baseline"],"event":y})
    sides=[]
    for side,data in (("candidate",crows),("baseline",brows)):
        try:sides.append(dep.evaluate({"edges":req["edges"],"empty_bins":req["empty_bins"],"observations":data}))
        except dep.Refusal as e:refuse(side+":"+str(e))
    c,b=sides;n=len(rows);cand=candidate_loss/n;base=baseline_loss/n
    if c["count"]!=n or b["count"]!=n or c["event_rate"]!=b["event_rate"]:refuse("paired_identity_failure")
    if cand!=F(c["grouped_decomposition"]["raw_brier"]) or base!=F(b["grouped_decomposition"]["raw_brier"]):
        refuse("direct_loss_identity_failure")
    direct=sum(deltas,F())/n
    grouped=signed_attribution(c["grouped_decomposition"],b["grouped_decomposition"])
    ties=signed_attribution(c["exact_probability_decomposition"],b["exact_probability_decomposition"])
    if direct!=cand-base or direct!=F(grouped["raw_candidate_minus_baseline"]) or direct!=F(ties["raw_candidate_minus_baseline"]) or F(ties["residual_change"])!=0:
        refuse("paired_change_identity_failure")
    counts={"candidate_lower_loss":sum(d<0 for d in deltas),"equal_loss":sum(d==0 for d in deltas),"candidate_higher_loss":sum(d>0 for d in deltas)}
    if sum(counts.values())!=n:refuse("paired_count_identity_failure")
    return {"count":n,"event_rate":c["event_rate"],"candidate_raw_brier":rational(cand),"baseline_raw_brier":rational(base),
            "candidate_minus_baseline":rational(direct),"direct_loss_delta_sum":rational(sum(deltas,F())),
            "brier_skill_vs_baseline":rational(1-cand/base) if base else None,
            "skill_undefined_reason":None if base else "zero_baseline_brier",
            "paired_loss_counts":counts,"grouped_change_attribution":grouped,"exact_probability_change_attribution":ties,
            "candidate":c,"baseline":b,"dependency":{"head":DEP_HEAD,"sha256":DEP_SHA},
            "scope":"paired_empirical_sample_only"}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:refuse("duplicate_json_key")
        d[k]=v
    return d
def main():
    def emit(v,rc=0):
        print(json.dumps(v,sort_keys=True,separators=(",",":")));return rc
    raw=sys.stdin.buffer.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:return emit({"error":"input_limit"},2)
    try:
        req=json.loads(raw.decode("utf-8"),parse_float=Decimal,parse_constant=lambda _:refuse("nonfinite"),object_pairs_hook=unique)
        return emit(evaluate_pair(req,load_dependency()))
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,UnicodeError,InvalidOperation,OverflowError,RecursionError,TypeError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
