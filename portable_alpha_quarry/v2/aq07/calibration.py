"""Exact empirical grouped Brier decomposition; offline, no external data."""
import sys,json,bisect
from decimal import Decimal,InvalidOperation
from fractions import Fraction as F

MAX_ROWS=10000
MAX_BYTES=2*1024*1024
MAX_BINS=50
class Refusal(ValueError): pass
def refuse(c): raise Refusal(c)
def probability(v):
    if type(v) not in (int,Decimal): refuse("probability_type")
    d=Decimal(v)
    if not d.is_finite() or not 0<=d<=1: refuse("probability_range")
    _,digits,exp=d.as_tuple()
    if len(digits)>24 or abs(exp)>40: refuse("probability_precision_limit")
    return F(d)
def rational(x):
    return str(x.numerator) if x.denominator==1 else f"{x.numerator}/{x.denominator}"
def group(rows,pbar,n):
    k=len(rows)
    if not k:
        return None
    pm=sum((p for p,y in rows),F())/k
    ym=F(sum(y for p,y in rows),k)
    w=F(k,n)
    rel=w*(pm-ym)**2
    res=w*(ym-pbar)**2
    var=sum(((p-pm)**2 for p,y in rows),F())/k
    cov=sum(((p-pm)*(y-ym) for p,y in rows),F())/k
    raw=sum(((p-y)**2 for p,y in rows),F())/n
    correction=w*(var-2*cov)
    return {"count":k,"mean_probability":pm,"event_rate":ym,"reliability":rel,
            "resolution":res,"within_probability_variance":var,"within_probability_event_covariance":cov,
            "weighted_residual":correction,"weighted_raw_brier":raw}
def totals(gs,u,raw):
    rel=sum((g["reliability"] for g in gs),F())
    res=sum((g["resolution"] for g in gs),F())
    correction=sum((g["weighted_residual"] for g in gs),F())
    grouped=rel-res+u
    residual=raw-grouped
    if residual!=correction: refuse("identity_failure")
    return {"reliability":rational(rel),"resolution":rational(res),"uncertainty":rational(u),
            "group_mean_brier":rational(grouped),"raw_brier":rational(raw),
            "residual":rational(residual),"within_variance_minus_twice_covariance":rational(correction),
            "identity_exact":True}
def evaluate(req):
    if not isinstance(req,dict) or set(req)!={"edges","empty_bins","observations"}: refuse("request_schema")
    raw_edges=req["edges"]
    if not isinstance(raw_edges,list) or not 2<=len(raw_edges)<=MAX_BINS+1: refuse("edge_count")
    edges=[probability(v) for v in raw_edges]
    if edges[0]!=0 or edges[-1]!=1 or any(a>=b for a,b in zip(edges,edges[1:])): refuse("edge_order")
    empty=req["empty_bins"]
    if empty not in ("include","omit","reject"): refuse("empty_policy")
    raw_rows=req["observations"]
    if not isinstance(raw_rows,list) or not 1<=len(raw_rows)<=MAX_ROWS: refuse("row_count")
    rows=[];groups=[[] for _ in edges[1:]];ties={}
    for row in raw_rows:
        if not isinstance(row,dict) or set(row)!={"probability","event"}: refuse("observation_schema")
        p=probability(row["probability"]);y=row["event"]
        if type(y) is not int or y not in (0,1): refuse("event_invalid")
        rows.append((p,y))
        i=min(len(groups)-1,bisect.bisect_right(edges,p)-1)
        groups[i].append((p,y))
        ties.setdefault(p,[]).append((p,y))
    n=len(rows)
    rate=F(sum(y for p,y in rows),n)
    u=rate*(1-rate)
    raw=sum(((p-y)**2 for p,y in rows),F())/n
    report=[];summary_groups=[];empty_count=0
    for i,rows_in_group in enumerate(groups):
        g=group(rows_in_group,rate,n)
        item={"index":i,"lower":rational(edges[i]),"upper":rational(edges[i+1]),
              "upper_inclusive":i==len(groups)-1}
        if g is None:
            empty_count+=1
            if empty=="reject": refuse("empty_bin")
            if empty=="omit": continue
            item.update({"count":0,"mean_probability":None,"event_rate":None,"reliability":None,
                         "resolution":None,"within_probability_variance":None,"within_probability_event_covariance":None,
                         "weighted_residual":None,"weighted_raw_brier":None})
        else:
            summary_groups.append(g)
            item.update({k:rational(v) if isinstance(v,F) else v for k,v in g.items()})
        report.append(item)
    tie_groups=[group(v,rate,n) for v in ties.values()]
    tie=totals(tie_groups,u,raw)
    if tie["residual"]!="0": refuse("tie_identity_failure")
    grouped=totals(summary_groups,u,raw)
    return {"count":n,"event_rate":rational(rate),"bins":report,"empty_bin_count":empty_count,
            "grouped_decomposition":grouped,"exact_probability_decomposition":tie,
            "distinct_probabilities":len(ties),"repeated_probability_groups":sum(len(v)>1 for v in ties.values()),
            "scope":"empirical_sample_only"}
def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: refuse("duplicate_json_key")
        result[k]=v
    return result
def main():
    def emit(v,rc=0):
        print(json.dumps(v,sort_keys=True,separators=(",",":")));return rc
    data=sys.stdin.buffer.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES: return emit({"error":"input_limit"},2)
    try:
        req=json.loads(data.decode("utf-8"),parse_float=Decimal,parse_constant=lambda _:refuse("nonfinite"),object_pairs_hook=unique)
        return emit(evaluate(req))
    except Refusal as e: return emit({"error":str(e)},2)
    except (ValueError,UnicodeError,InvalidOperation,OverflowError,RecursionError): return emit({"error":"invalid_request"},2)
if __name__=="__main__": sys.exit(main())
