"""Two caller-declared rounding policy sensitivity, exact finite synthetic correction alternatives."""
import copy,hashlib,itertools,json,pathlib,re,sys,types
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
PARENT="e5ac5d06f0806c101c7b91af56934ff717523cd6"
PINS={"controls.py":"3d4a65edae0bdc101afd6fc392d5036c41e6010a9dd99d9f66675f2e2233d9ad",
      "quantity_identity.py":"664fedcdbb41d8a412e1a3e784aed204a47f846fc0f74d70f2fe8fde61a2e05d",
      "scenario.py":"9b2a45e5be8a430e09854a127da1ca512fccfec6606fd8693a2db830b3f2a64f",
      "dossier.py":"b8902f78ec8daa4b9526048f1b50c996e2b1e27ab2b2fba34e988e01e4577aea",
      "alternatives.py":"e7d9739880561cb1ccc5a9994082fb43ceae34b65234fbaa540116bcbbac89a4"}
ORDER=("controls.py","quantity_identity.py","scenario.py","dossier.py","alternatives.py")
MAX_BYTES=262144
MAX_WORK=16384
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
ROUND={"half_even":ROUND_HALF_EVEN,"half_up":ROUND_HALF_UP}
class Refusal(ValueError):pass
def fail(c="invalid_request"):raise Refusal(c)
def compact(o):return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(o):return hashlib.sha256(compact(o)).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail("duplicate_json_key")
        d[k]=v
    return d
def keys(o,names):
    if type(o) is not dict or set(o)!=set(names):fail()
def fixed():
    base=pathlib.Path(__file__).resolve().parent/"pinned";raws={}
    for name,digest in PINS.items():
        with (base/name).open("rb") as f:b=f.read(32769)
        if len(b)>32768 or hashlib.sha256(b).hexdigest()!=digest:fail("source_pin")
        raws[name]=b
    mods={}
    for name in ORDER:
        mod=types.ModuleType(name[:-3]);mod.__file__=str(base/name)
        sys.modules[mod.__name__]=mod
        exec(compile(raws[name],"<reviewed-aq11-"+name+">","exec"),mod.__dict__)
        mods[name]=mod
    return mods["alternatives.py"]
def materialize(source,pol):
    o=copy.deepcopy(source)
    o["inventory"]["rounding"]=pol["rounding"];o["round_at"]=pol["round_at"]
    return o
def group(row):return compact([row["key"],row["unit"]])
def qtykey(row):return compact(row["key"])
def fixedpoint(n,scale):
    return None if n is None else format(n.copy_abs() if n==0 else n,"."+str(scale)+"f")
def independent(original,changed,policy):
    """Separate arithmetic oracle; only validated B input enters this function."""
    rows=original["inventory"]["rows"];after=changed["inventory"]["rows"];controls=original["controls"]
    scale=original["inventory"]["amount_scale"]
    gs={};units={}
    for i,row in enumerate(rows):
        k=group(row)
        gs.setdefault(k,{"key":row["key"],"unit":row["unit"],"indices":[],"controls":[]})["indices"].append(i)
        units.setdefault(qtykey(row),set()).add(row["unit"])
    for i,c in enumerate(controls):
        k=group(c)
        gs.setdefault(k,{"key":c["key"],"unit":c["unit"],"indices":[],"controls":[]})["controls"].append((i,Decimal(c["total"])))
    mismatches=0;fail_groups=0;out=[];effects={}
    with localcontext() as ctx:
        ctx.prec=60;quantum=Decimal(1).scaleb(-scale)
        def q(x):return x.quantize(quantum,rounding=ROUND[policy["rounding"]])
        def fmt(v):return fixedpoint(v,scale)
        for k,g in gs.items():
            ix=g["indices"];cs=g["controls"]
            old=[Decimal(rows[i]["amount"]) for i in ix];new=[Decimal(after[i]["amount"]) for i in ix]
            rawproducts=[Decimal(rows[i]["quantity"])*Decimal(rows[i]["unit_price"]) for i in ix]
            expected=[q(x) for x in rawproducts]
            oldsum=sum(old,Decimal(0));newsum=sum(new,Decimal(0))
            prior_actual=q(oldsum) if policy["round_at"]=="aggregate" else sum((q(x) for x in old),Decimal(0))
            actual=q(newsum) if policy["round_at"]=="aggregate" else sum((q(x) for x in new),Decimal(0))
            expected_sum=sum(expected,Decimal(0));agg=q(sum(rawproducts,Decimal(0)))
            prior_mismatch=[i for i,v,w in zip(ix,old,expected) if v!=w]
            mismatch=[i for i,v,w in zip(ix,new,expected) if v!=w]
            adjust=[i for i in ix if rows[i]["amount"]!=after[i]["amount"]]
            net=sum((Decimal(after[i]["amount"])-Decimal(rows[i]["amount"]) for i in adjust),Decimal(0))
            if newsum-oldsum!=net or actual-prior_actual!=net:raise RuntimeError("oracle_conservation")
            issues=[]
            if not ix:issues.append("missing_source")
            if not cs:issues.append("missing_control")
            if len(cs)>1:issues.append("duplicate_control")
            before_delta=prior_actual-cs[0][1] if ix and len(cs)==1 else None
            delta=actual-cs[0][1] if ix and len(cs)==1 else None
            if delta is not None and delta!=0:issues.append("total_mismatch")
            mismatches+=len(mismatch);fail_groups+=bool(issues)
            entry={"key":g["key"],"unit":g["unit"],"source_indices":ix,"control_indices":[i for i,_ in cs],
               "before_declared_total":fmt(prior_actual) if ix else None,
               "after_declared_total":fmt(actual) if ix else None,"net_amount_change":fmt(net),
               "expected_per_row_product_total":fmt(expected_sum) if ix else None,
               "rounded_aggregate_product":fmt(agg) if ix else None,
               "rounding_scope_delta":fmt(agg-expected_sum) if ix else None,
               "before_row_mismatch_indices":prior_mismatch,"after_row_mismatch_indices":mismatch,
               "before_control_delta":fmt(before_delta),"after_control_delta":fmt(delta),
               "control_issues":issues,"conserved":True}
            out.append(entry)
            if adjust:
                effects[k]={"key":g["key"],"unit":g["unit"],"adjusted_indices":sorted(adjust),
                   "net_amount_change":fmt(net),"before_declared_amount_total":fmt(prior_actual),"after_declared_amount_total":fmt(actual),
                   "before_control_delta":fmt(before_delta),"after_control_delta":fmt(delta),
                   "before_row_mismatch_indices":prior_mismatch,"after_row_mismatch_indices":mismatch,"conserved":True}
    mixed=sum(len(v)>1 for v in units.values())
    return {"balanced":mismatches==0 and mixed==0 and fail_groups==0,"identity_mismatch_count":mismatches,
      "mixed_unit_item_count":mixed,"failed_control_group_count":fail_groups,"groups":out},effects
def run(req):
    keys(req,("operation","source","source_sha256","policies","alternatives"))
    if req["operation"]!="compare_rounding_policy_alternatives":fail()
    source=req["source"];keys(source,("inventory","controls","aq10_link"))
    inv=source["inventory"];keys(inv,("rows","amount_scale","value_unit"));digest=sha(source)
    if req["source_sha256"]!=digest:fail("source_binding_mismatch")
    rows=inv["rows"];ctrls=source["controls"]
    if type(rows) is not list or not 1<=len(rows)<=512 or type(ctrls) is not list or len(ctrls)>512:fail()
    policies=req["policies"]
    if type(policies) is not list or len(policies)!=2:fail("policy_count")
    for p in policies:
        keys(p,("id","rounding","round_at"))
        if type(p["id"]) is not str or not ID.fullmatch(p["id"]) or p["rounding"] not in ROUND or p["round_at"] not in ("aggregate","per_row"):fail("policy_invalid")
    if policies[0]["id"]==policies[1]["id"] or (policies[0]["rounding"],policies[0]["round_at"])==(policies[1]["rounding"],policies[1]["round_at"]):fail("duplicate_policy")
    alts=req["alternatives"]
    if type(alts) is not list or len(alts)>24:fail()
    groups={}
    for x in alts:
        keys(x,("id","index","original_row_sha256","original_amount","new_amount"))
        if type(x["index"]) is not int or not 0<=x["index"]<len(rows) or type(x["id"]) is not str or not ID.fullmatch(x["id"]):fail()
        groups.setdefault(x["index"],[]).append(x)
    count=1
    for g in groups.values():count*=len(g)+1
    if count>256 or 2*count*(len(rows)+len(ctrls))>MAX_WORK:fail("policy_work_limit")
    engine=fixed();runs=[]
    for pol in policies:
        base=materialize(source,pol);h=sha(base)
        try:result=engine.run({"operation":"compare_alternatives","baseline":base,"baseline_sha256":h,"alternatives":alts})
        except engine.Refusal as e:fail("B_refused:"+str(e))
        if result["baseline_sha256"]!=h or result["evaluated_combinations"]!=count or result["selected_alternative"] is not None or result["applied"] is not False or sha(base)!=h:raise RuntimeError("B_contract")
        runs.append((h,result))
    ordered=[[None]+sorted(g,key=lambda c:c["id"]) for _,g in sorted(groups.items())]
    outcomes=[];counts={k:0 for k in ("both","first_only","second_only","neither")}
    for i,choice in enumerate(itertools.product(*ordered)):
        chosen=[x for x in choice if x];ids=[x["id"] for x in chosen];hyp=copy.deepcopy(source)
        for x in chosen:hyp["inventory"]["rows"][x["index"]]["amount"]=x["new_amount"]
        reports=[]
        for p,(basehash,rr) in zip(policies,runs):
            result=rr["combinations"][i]
            if result["selected_ids"]!=ids or result["changed_row_count"]!=len(ids) or result["hypothetical_sha256"]!=sha(materialize(hyp,p)) or result["applied"] is not False:raise RuntimeError("B_hypothesis_contract")
            oracle,effects=independent(source,hyp,p)
            for k in ("balanced","identity_mismatch_count","mixed_unit_item_count","failed_control_group_count"):
                if result[k]!=oracle[k]:raise RuntimeError("B_oracle_mismatch:"+k)
            observed={group(x):dict(x,adjusted_indices=sorted(x["adjusted_indices"])) for x in result["group_effects"]}
            if observed!=effects or len(observed)!=len(result["group_effects"]):raise RuntimeError("B_group_conservation_mismatch")
            reports.append({"policy_id":p["id"],"hypothetical_policy_sha256":result["hypothetical_sha256"],**oracle})
        truth=[v["balanced"] for v in reports]
        label="both" if all(truth) else "first_only" if truth[0] else "second_only" if truth[1] else "neither"
        counts[label]+=1
        outcomes.append({"selected_ids":ids,"classification":label,"hypothetical_source_sha256":sha(hyp),"by_policy":reports,"applied":False})
    if sha(source)!=digest or len(outcomes)!=count:raise RuntimeError("source_mutation_or_enumeration")
    return {"schema":"aq11.correction-policy-sensitivity.v1","source_sha256":digest,"row_sha256":[sha(x) for x in rows],
        "source_commit":PARENT,"source_pins":PINS,"policies":policies,
        "policy_baselines":[{"policy_id":p["id"],"policy_baseline_sha256":h,"B_receipt_sha256":sha(r),
          "balanced_count":r["balanced_count"],"baseline_status":r["baseline_status"],"baseline_aq10_link":r["baseline_aq10_link"]} for p,(h,r) in zip(policies,runs)],
        "evaluated_combinations":count,"B_policy_invocations":2,"classification_counts":counts,"combinations":outcomes,
        "selected_alternative":None,"selected_policy":None,"applied":False,
        "meaning":"Fixed finite synthetic alternative sensitivity only. Neither policy nor correction is recommended, selected or applied."}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:fail("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail("nonfinite"))
        o=run(req);code=0
    except Refusal as e:o={"error":str(e)};code=2
    except (ValueError,TypeError,UnicodeError,RecursionError,ArithmeticError,OSError,KeyError):o={"error":"invalid_request"};code=2
    except RuntimeError as e:o={"error":"internal_inconsistency","detail":str(e)};code=3
    sys.stdout.buffer.write(compact(o)+b"\n");return code
if __name__=="__main__":sys.exit(main())
