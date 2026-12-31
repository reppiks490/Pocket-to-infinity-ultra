"""AQ09 V3-B generated-template semantic scenario identity; exact cached values only."""
import sys,json,itertools
import changes_pinned as prior
MAX=800000
class Refusal(ValueError):pass
def need(ok,code):
    if not ok:raise Refusal(code)
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate_json_key");d[k]=v
    return d
def model(name,obj):
    need(type(obj) is dict and set(obj)=={"assumptions","workbook_base64"},name+"_schema")
    q=obj["assumptions"]
    # Duplicate axis entries produce ambiguous factor identities; refuse, not deduplicate.
    if type(q) is dict:
        for key in ("quantities","unit_cost_cents","batches"):
            x=q.get(key)
            if type(x) is list and all(type(v) is int for v in x):
                need(len(x)==len(set(x)),name+"_ambiguous_duplicate_factor")
    try:lit,f,g,values,meta=prior.side(name,obj)
    except prior.Refusal as exc:raise Refusal(str(exc))
    # Only after V3-A strict reconciliation and graph checks: co-index ordered declared
    # factors with the actual template cache coordinates. Identity excludes title/fixed cost.
    result={}
    for r,identity in enumerate(itertools.product(q["quantities"],q["unit_cost_cents"],q["batches"]),2):
        cache={c:values["scenarios!"+c+str(r)] for c in "BCDEFGH"}
        typed=(cache["B"],cache["C"],cache["D"])
        need(typed==identity and all(type(x) is int for x in typed),name+"_factor_cache_mismatch")
        need(typed not in result,name+"_ambiguous_duplicate_identity")
        result[typed]=(r,cache)
    need(len(result)==meta["scenario_count"],name+"_scenario_count")
    return result,meta,q
def impact(q):
    need(type(q) is dict and set(q)=={"schema","before","after"} and q["schema"]=="aq09-semantic-grid-impact-v1","request_schema")
    a,A,aq=model("before",q["before"]);b,B,bq=model("after",q["after"])
    old=sorted(a.keys()-b.keys());new=sorted(b.keys()-a.keys());both=sorted(a.keys()&b.keys())
    surviving=[];moved=0;changed=0
    for k in both:
        r,v=a[k];s,V=b[k]
        change=[{"column":c,"before":v[c],"after":V[c],"changed":v[c]!=V[c]} for c in "BCDEFGH"]
        moved+=r!=s;changed+=sum(x["changed"] for x in change)
        surviving.append({"identity":list(k),"before_row":r,"after_row":s,"moved":r!=s,
            "coordinate_map":[{"column":c,"before_cell":"Scenarios!"+c+str(r),"after_cell":"Scenarios!"+c+str(s)} for c in "ABCDEFGH"],
            "cache_comparison":change})
    need(len(a)==len(old)+len(both) and len(b)==len(new)+len(both),"identity_conservation")
    return {"schema":"aq09-semantic-grid-result-v1","scope":"synthetic_AQ10_generated_model_exact_factor_identity_only",
        "identity_fields":["quantity_per_batch","unit_cost_cents","batches"],"identity_excludes":["fixed_cost_cents","title","row_number"],
        "cache_columns":{"B":"quantity_per_batch","C":"unit_cost_cents","D":"batches","E":"fixed_cost_cents","F":"total_units","G":"variable_cost_cents","H":"total_cost_cents"},
        "before":A,"after":B,"global_assumption_change":{k:{"before":aq[k],"after":bq[k]} for k in ("fixed_cost_cents","title")},
        "counts":{"before":len(a),"after":len(b),"surviving":len(both),"moved":moved,"same_coordinate":len(both)-moved,
            "introduced":len(new),"removed":len(old),"changed_matched_caches":changed},
        "surviving":surviving,"introduced":[{"identity":list(k),"after_row":b[k][0]} for k in new],
        "removed":[{"identity":list(k),"before_row":a[k][0]} for k in old],
        "recalculation_executed":False,
        "limitations":"Semantic identity is exact ordered typed factor tuple only for this fixed generated template; not universal workbook/business identity. Duplicate ambiguity refused. Introduced/removed rows are not compared. No arbitrary spreadsheet evaluation or source authenticity."}
def main():
    def emit(o,rc):print(json.dumps(o,sort_keys=True,separators=(",",":")));return rc
    data=sys.stdin.buffer.read(MAX+1)
    if len(data)>MAX:return emit({"error":"input_limit"},2)
    try:
        q=json.loads(data.decode("utf8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite")))
        return emit(impact(q),0)
    except Refusal as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,UnicodeError,RecursionError,RuntimeError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
