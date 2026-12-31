"""Fixed two-cohort empirical binary policy selection and unchanged holdout audit."""
import sys,json,re,hashlib,bisect
from decimal import Decimal,InvalidOperation
from fractions import Fraction as F
MAX_INPUT=4*1024*1024
MAX_ROWS=10000
MAX_CANDIDATES=128
SENTINEL=F(2)  # domain endpoint >1; serialized null; never observed-max-dependent
class Refusal(ValueError):pass
def need(ok,code):
    if not ok:raise Refusal(code)
def keys(v,k,code):need(type(v) is dict and set(v)==set(k.split()),code)
def exact(v,kind,upper):
    need(type(v) in (int,Decimal),kind+"_type")
    d=Decimal(v);need(d.is_finite() and 0<=d<=upper,kind+"_range")
    _,digits,ex=d.as_tuple();need(len(digits)<=24 and abs(ex)<=40,kind+"_precision_limit");return F(d)
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate_json_key");d[k]=v
    return d
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def cohort(raw,name):
    need(type(raw) is list and 1<=len(raw)<=MAX_ROWS,name+"_row_count")
    ids=set();rows=[]
    for r in raw:
        keys(r,"id probability event",name+"_row_schema")
        i=r["id"];need(type(i) is str and re.fullmatch(r"syn_[A-Za-z0-9_-]{1,48}",i),name+"_id")
        need(i not in ids,name+"_duplicate_id");ids.add(i)
        p=exact(r["probability"],name+"_probability",1);y=r["event"]
        need(type(y) is int and y in (0,1),name+"_event")
        rows.append((i,p,y))
    return rows,ids,sha([{"id":i,"probability":str(p),"event":y} for i,p,y in sorted(rows)])
def prepare(rows):
    # Explicit row counts sorted once; prefix sums include exact tied probability groups.
    s=sorted((p,y) for _,p,y in rows);ps=[];e0=[0];e1=[0]
    for p,y in s:
        ps.append(p);e0.append(e0[-1]+(y==0));e1.append(e1[-1]+(y==1))
    return ps,e0,e1
def metrics(pre,pair,w):
    ps,e0,e1=pre;n=len(ps);lo,hi=pair;i,j=bisect.bisect_left(ps,lo),bisect.bisect_left(ps,hi)
    tn,fn=e0[i],e1[i];fp,tp=e0[-1]-e0[j],e1[-1]-e1[j];a0,a1=e0[j]-e0[i],e1[j]-e1[i]
    covered=tn+fn+tp+fp;loss=w["false_positive"]*fp+w["false_negative"]*fn+w["abstain"]*(a0+a1)
    return {"count":n,"tn":tn,"tp":tp,"fn":fn,"fp":fp,"abstain_event0":a0,"abstain_event1":a1,"covered":covered,
        "coverage":str(F(covered,n)),"covered_error":str(F(fp+fn,covered)) if covered else None,
        "total_loss":str(loss),"mean_loss":str(loss/n)}
def policy(pair):
    return {"low":None if pair[0]==SENTINEL else str(pair[0]),"high":None if pair[1]==SENTINEL else str(pair[1])}
def evaluate(q):
    keys(q,"schema selection holdout candidate_policies selection_min_coverage loss","request_schema")
    need(q["schema"]=="aq07-heldout-policy-v1","request_schema")
    keys(q["loss"],"false_positive false_negative abstain","loss_schema")
    w={k:exact(x,"loss",10**9) for k,x in q["loss"].items()}
    minimum=exact(q["selection_min_coverage"],"coverage",1)
    raw=q["candidate_policies"];need(type(raw) is list and 1<=len(raw)<=MAX_CANDIDATES,"candidate_count")
    pairs=set()
    for r in raw:
        keys(r,"low high","policy_schema")
        p=tuple(SENTINEL if r[k] is None else exact(r[k],"threshold",1) for k in ("low","high"))
        need(p[0]<=p[1],"policy_order");need(p not in pairs,"duplicate_policy");pairs.add(p)
    pairs=sorted(pairs)
    a,ai,ah=cohort(q["selection"],"selection")
    b,bi,bh=cohort(q["holdout"],"holdout")
    need(not ai&bi,"cohort_id_overlap")
    train=prepare(a);results=[];best=None;ties=[]
    for i,p in enumerate(pairs):
        m=metrics(train,p,w);feasible=F(m["coverage"])>=minimum
        results.append({"policy":policy(p),"metrics":m,"coverage_feasible":feasible})
        if feasible:
            cost=F(m["total_loss"])
            if best is None or cost<best:best=cost;ties=[i]
            elif cost==best:ties.append(i)
    need(best is not None,"no_feasible_selection_policy")
    winner=ties[0];pair=pairs[winner];selected=results[winner]["metrics"]
    # Selection finalized before any holdout metric calculation; one unchanged pair, not a candidate sweep.
    lock=policy(pair)|{"rule":"p<low:0; p>=high:1; otherwise abstain; null is above the entire [0,1] domain",
        "loss":{k:str(v) for k,v in sorted(w.items())},"selection_min_coverage":str(minimum),
        "selection_rule":"min_selection_total_loss_subject_to_min_coverage_then_lex_numeric_cuts_null_last",
        "selection_sha256":ah,"candidate_set_sha256":sha([policy(p) for p in pairs])}
    lock_sha=sha(lock)
    hold=metrics(prepare(b),pair,w)
    delta={k:str(F(hold[k])-F(selected[k])) if hold[k] is not None and selected[k] is not None else None for k in ("coverage","covered_error","mean_loss")}
    return {"schema":"aq07-heldout-policy-result-v1","scope":"synthetic_two_explicit_retrospective_cohorts_only",
       "selection_sha256":ah,"holdout_sha256":bh,"unique_disjoint_ids":True,
       "selection_candidates":results,"selected_policy_index":winner,"selection_tied_minimum_indices":ties,
       "policy_lock":lock,"policy_lock_sha256":lock_sha,"selection_metrics":selected,"holdout_metrics":hold,
       "holdout_policy_evaluations":1,"holdout_minus_selection":delta,
       "holdout_meets_selection_coverage":F(hold["coverage"])>=minimum,
       "limitations":"ID disjointness is syntactic, not proof of statistical independence, chronology, prospective precommitment, representativeness or future outcomes. No holdout reoptimization, training or inference."}
def main():
    def emit(v,rc):print(json.dumps(v,sort_keys=True,separators=(",",":")));return rc
    data=sys.stdin.buffer.read(MAX_INPUT+1)
    if len(data)>MAX_INPUT:return emit({"error":"input_limit"},2)
    try:
        q=json.loads(data.decode("utf-8"),parse_float=Decimal,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite")),object_pairs_hook=unique)
        return emit(evaluate(q),0)
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError,InvalidOperation):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
