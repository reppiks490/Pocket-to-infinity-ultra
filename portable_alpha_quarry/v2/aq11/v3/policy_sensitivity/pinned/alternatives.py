"""Read-only enumeration of bounded explicit synthetic reconciliation alternatives."""
import itertools,json,re,sys
from decimal import Decimal,localcontext
import dossier
MAX_BYTES=262144
MAX_ALTERNATIVES=24
MAX_COMBINATIONS=256
MAX_ROW_WORK=16384
IDENT=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
class Refusal(ValueError):pass
def reject(reason="invalid_request"):raise Refusal(reason)
def keys(obj,names):
    if type(obj) is not dict or set(obj)!=set(names):reject()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:reject()
        d[k]=v
    return d
def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def adjustment(c):
    return {k:c[k] for k in ("index","original_row_sha256","original_amount","new_amount")}
def hypothesis(base,digest,chosen,id):
    rr=dossier.run({"baseline":base,"scenarios":[{"id":id,"baseline_sha256":digest,"adjustments":[adjustment(c) for c in chosen]}]})
    if rr["baseline_sha256"]!=digest or len(rr["scenarios"])!=1:raise RuntimeError("baseline_inconsistency")
    return rr["scenarios"][0]

def run(req):
    keys(req,("operation","baseline","baseline_sha256","alternatives"))
    if req["operation"]!="compare_alternatives":reject()
    base=req["baseline"];digest=dossier.sha(base)
    if req["baseline_sha256"]!=digest:reject("baseline_binding_mismatch")
    original=dossier.run({"baseline":base,"scenarios":[]})
    baseline=original["baseline"]
    if original["baseline_sha256"]!=digest:raise RuntimeError("baseline_inconsistency")
    rows=base["inventory"]["rows"];scale=base["inventory"]["amount_scale"]
    alts=req["alternatives"]
    if type(alts) is not list or len(alts)>MAX_ALTERNATIVES:reject()
    grouping={};ids=set();exact_options=set()
    for c in alts:
        keys(c,("id","index","original_row_sha256","original_amount","new_amount"))
        id,index=c["id"],c["index"]
        if type(id) is not str or not IDENT.fullmatch(id) or id in ids:reject("duplicate_or_invalid_id")
        if type(index) is not int or not 0<=index<len(rows):reject("invalid_row_index")
        if c["original_row_sha256"]!=dossier.sha(rows[index]) or c["original_amount"]!=rows[index]["amount"]:
            reject("original_row_binding_mismatch")
        if type(c["new_amount"]) is not str:reject()
        option=(index,c["new_amount"])
        if option in exact_options:reject("duplicate_exact_alternative")
        exact_options.add(option);ids.add(id);grouping.setdefault(index,[]).append(c)
    combo=1
    for g in grouping.values():combo*=len(g)+1
    if combo>MAX_COMBINATIONS or combo*len(rows)>MAX_ROW_WORK:reject("combination_limit")
    # Validate every candidate separately against pinned V3-A prior to enumeration.
    # Even an apparently inferior candidate cannot be silently omitted on error.
    for i,c in enumerate(alts):
        hypothesis(base,digest,[c],"validate-"+str(i))
        if Decimal(c["new_amount"])==Decimal(rows[c["index"]]["amount"]):reject("numeric_no_change")
    ordered=[(i,sorted(g,key=lambda c:c["id"])) for i,g in sorted(grouping.items())]
    vectors=[[None]+g for _,g in ordered]
    combinations=[];min_count=None;min_ties=[];numeric_patterns=set();balanced_count=0
    for number,options in enumerate(itertools.product(*vectors)):
        chosen=[c for c in options if c is not None]
        ids=[c["id"] for c in chosen]
        if chosen:
            h=hypothesis(base,digest,chosen,"hyp-"+str(number));r=h["report"];effects=h["effects"];hhash=h["hypothetical_sha256"]
            if h["applied"] is not False:raise RuntimeError("unexpected_mutation")
        else:
            r=baseline;effects=[];hhash=digest
        balanced=r["status"]=="balanced"
        combinations.append({"selected_ids":ids,"changed_row_count":len(chosen),"balanced":balanced,"status":r["status"],
                             "hypothetical_sha256":hhash,"identity_mismatch_count":sum(x["status"]=="mismatch" for x in r["identity"]["rows"]),
                             "mixed_unit_item_count":len(r["identity"]["mixed_unit_items"]),"failed_control_group_count":r["controls"]["failed_groups"],
                             "group_effects":effects,"applied":False})
        if balanced:
            balanced_count+=1;count=len(chosen)
            with localcontext() as ctx:
                ctx.prec=40
                pattern=tuple((c["index"],format(abs(Decimal(c["new_amount"])) if Decimal(c["new_amount"])==0 else Decimal(c["new_amount"]),"."+str(scale)+"f")) for c in chosen)
            if min_count is None or count<min_count:
                min_count=count;min_ties=[];numeric_patterns=set()
            if count==min_count:min_ties.append(ids);numeric_patterns.add(pattern)
    if len(combinations)!=combo or dossier.sha(base)!=digest:raise RuntimeError("enumeration_or_mutation")
    return {"schema":"aq11.correction-alternatives.v1","baseline_sha256":digest,
            "baseline_status":baseline["status"],"baseline_controls_status":baseline["controls"]["status"],
            "baseline_aq10_link":baseline["aq10_link"],"validated_alternatives":len(alts),
            "alternative_groups":[{"index":i,"ids":[c["id"] for c in g],"no_change_allowed":True} for i,g in ordered],
            "evaluated_combinations":combo,"balanced_count":balanced_count,"unbalanced_count":combo-balanced_count,
            "minimum_changed_row_count":min_count,"minimum_ties":sorted(min_ties),"minimum_distinct_numeric_patterns":len(numeric_patterns),
            "combinations":combinations,"selected_alternative":None,"applied":False,
            "meaning":"finite caller-supplied synthetic hypotheses only; no recommended or applied correction"}

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:reject("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:reject())
        print(canonical(run(req)));return 0
    except Refusal as e:
        print(canonical({"error":str(e)}));return 2
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError):
        print('{"error":"invalid_request"}');return 2
    except RuntimeError:
        print('{"error":"internal_inconsistency"}');return 3
if __name__=="__main__":sys.exit(main())
