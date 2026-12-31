"""Bounded synthetic binary selective decision audit (retrospective only)."""
import sys,json
from decimal import Decimal,InvalidOperation
from fractions import Fraction as F

MAX_BYTES=2*1024*1024
MAX_ROWS=10000
MAX_DISTINCT=64
class Refusal(ValueError): pass
def refuse(reason): raise Refusal(reason)
def exact(v,kind,upper):
    if type(v) not in (int,Decimal): refuse(kind+"_type")
    d=Decimal(v)
    if not d.is_finite() or not 0<=d<=upper: refuse(kind+"_range")
    _,digits,exponent=d.as_tuple()
    if len(digits)>24 or abs(exponent)>40: refuse(kind+"_precision_limit")
    return F(d)
def unique(items):
    out={}
    for k,v in items:
        if k in out: refuse("duplicate_json_key")
        out[k]=v
    return out
def evaluate(req):
    if type(req) is not dict or set(req)!={"schema","observations","loss"} or req["schema"]!="aq07-selective-v1":
        refuse("request_schema")
    weights=req["loss"]
    if type(weights) is not dict or set(weights)!={"false_positive","false_negative","abstain"}: refuse("loss_schema")
    fpw,fnw,abw=(exact(weights[k],"loss",10**9) for k in ("false_positive","false_negative","abstain"))
    rows=req["observations"]
    if type(rows) is not list or not 1<=len(rows)<=MAX_ROWS: refuse("row_count")
    buckets={};raw=F()
    for row in rows:
        if type(row) is not dict or set(row)!={"probability","event"}: refuse("observation_schema")
        p=exact(row["probability"],"probability",1);y=row["event"]
        if type(y) is not int or y not in (0,1): refuse("event_invalid")
        counts=buckets.setdefault(p,[0,0]);counts[y]+=1
        if len(buckets)>MAX_DISTINCT: refuse("distinct_limit")
        raw+=(p-y)**2
    n=len(rows);ps=sorted(buckets);m=len(ps)
    pre0=[0];pre1=[0]
    for p in ps:
        a,b=buckets[p]
        pre0.append(pre0[-1]+a);pre1.append(pre1[-1]+b)
    results=[];costs=[];best={}
    for i in range(m+1):
        for j in range(i,m+1):
            tn,fn=pre0[i],pre1[i];fp,tp=pre0[-1]-pre0[j],pre1[-1]-pre1[j]
            a0,a1=pre0[j]-pre0[i],pre1[j]-pre1[i]
            covered=tn+fn+fp+tp
            loss=fpw*fp+fnw*fn+abw*(a0+a1)
            results.append({"negative_cut":i,"positive_cut":j,"tn":tn,"fp":fp,"fn":fn,"tp":tp,
                "abstain_event0":a0,"abstain_event1":a1,"covered":covered,
                "coverage":str(F(covered,n)),"covered_error":str(F(fp+fn,covered)) if covered else None,
                "total_loss":str(loss),"mean_loss":str(loss/n)})
            costs.append(loss)
            if covered not in best or loss<best[covered]:best[covered]=loss
    # Strict Pareto dominance: maximize covered count and minimize weighted loss.
    nondominated={};lowest=None
    for c in sorted(best,reverse=True):
        v=best[c]
        if lowest is None or v<lowest:
            nondominated[c]=v;lowest=v
    frontier=[k for k,r in enumerate(results) if r["covered"] in nondominated and costs[k]==nondominated[r["covered"]]]
    return {"schema":"aq07-selective-result-v1","scope":"synthetic_retrospective_empirical_sample_only",
       "count":n,"event_count":pre1[-1],"raw_brier":str(raw/n),
       "loss":{"false_positive":str(fpw),"false_negative":str(fnw),"abstain":str(abw)},
       "cuts":[str(p) for p in ps]+[None],"cut_rule":"p<cuts[negative_cut]:0; p>=cuts[positive_cut]:1; otherwise abstain; null is above all observed probabilities",
       "policy_count":len(results),"policies":results,"frontier_policy_indices":frontier}
def main():
    def emit(value,rc=0):
        print(json.dumps(value,sort_keys=True,separators=(",",":")));return rc
    data=sys.stdin.buffer.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:return emit({"error":"input_limit"},2)
    try:
        req=json.loads(data.decode("utf-8"),parse_float=Decimal,parse_constant=lambda _:refuse("nonfinite"),object_pairs_hook=unique)
        return emit(evaluate(req))
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,UnicodeError,InvalidOperation,OverflowError,RecursionError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
