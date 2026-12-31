"""Explicit synthetic cost-edge sensitivity of one fixed primal/dual certificate."""
import copy,hashlib,json,re,sys
import dual_certificate as dual
MAX_BYTES=262144
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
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
def integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:reject()
    return x
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def sha(x):
    return hashlib.sha256(canonical(x).encode("ascii")).hexdigest()
def cost(x):
    return None if x is None else integer(x,-10**9,10**9)

def analyze(problem,cert,base,scenario):
    keys(scenario,("id","baseline_problem_sha256","baseline_certificate_sha256","changes"))
    sid=scenario["id"]
    if type(sid) is not str or not ID.fullmatch(sid):reject("scenario_id")
    if scenario["baseline_problem_sha256"]!=base["problem_sha256"] or scenario["baseline_certificate_sha256"]!=base["certificate_sha256"]:reject("baseline_binding_mismatch")
    a,c=problem["costs"],problem["capacities"];n,m=len(a),len(c)
    changes=scenario["changes"]
    if type(changes) is not list or not 1<=len(changes)<=n*m:reject("changes_limit")
    alter=copy.deepcopy(problem);matrix=alter["costs"];seen=set();witnesses=[]
    y,beta=cert["row_potentials"],cert["resource_multipliers"];cols=cert["columns"]
    for ch in changes:
        keys(ch,("row","column","old_cost","new_cost"))
        i,j=integer(ch["row"],0,n-1),integer(ch["column"],0,m-1)
        old,new=cost(ch["old_cost"]),cost(ch["new_cost"])
        if (i,j) in seen:reject("duplicate_edge_change")
        if old!=a[i][j]:reject("old_edge_binding_mismatch")
        if old==new:reject("no_edge_change")
        seen.add((i,j));matrix[i][j]=new
        witnesses.append({"row":i,"column":j,"old_cost":old,"new_cost":new,"selected":cols[i]==j,
                          "old_slack":None if old is None else old-y[i]-beta[j],
                          "new_slack":None if new is None else new-y[i]-beta[j],
                          "transition":"forbidden_to_allowed" if old is None else "allowed_to_forbidden" if new is None else "allowed_cost_change"})
    witnesses.sort(key=lambda x:(x["row"],x["column"]))
    allowed=forbidden=0;slacks=[];violations=[]
    for i,row in enumerate(matrix):
        sr=[]
        for j,v in enumerate(row):
            if v is None:forbidden+=1;sr.append(None);continue
            allowed+=1;s=v-y[i]-beta[j];sr.append(s)
            if s<0:violations.append({"row":i,"column":j,"slack":s})
        slacks.append(sr)
    chosen_forbidden=[{"row":i,"column":j} for i,j in enumerate(cols) if matrix[i][j] is None]
    chosen_nontight=[{"row":i,"column":j,"slack":slacks[i][j]} for i,j in enumerate(cols) if slacks[i][j] not in (None,0)]
    # Capacities and selected columns cannot change; validated base primal usage
    # and resource complementarity remain unchanged algebraically.
    feasible=not chosen_forbidden;dual_feasible=not violations
    candidate_dual=sum(y)+sum(cap*v for cap,v in zip(c,beta))
    if candidate_dual!=base["dual_objective"]:raise RuntimeError("fixed_dual_mutated")
    primal=sum(matrix[i][j] for i,j in enumerate(cols)) if feasible else None
    gap=primal-candidate_dual if feasible and dual_feasible else None
    if gap is not None and gap<0:raise RuntimeError("weak_duality_inconsistency")
    retained=feasible and dual_feasible and not chosen_nontight and gap==0
    psha=sha(alter);candidate_hash=None;replay={"status":"not_applicable_fixed_assignment_forbidden"}
    if feasible:
        candidate=copy.deepcopy(cert);candidate["problem_sha256"]=psha;candidate["declared_cost"]=primal
        candidate_hash=sha(candidate)
        try:
            receipt=dual.verify(alter,candidate)
            replay={"status":"accepted","receipt_sha256":sha(receipt)}
            if not retained:raise RuntimeError("pinned_verifier_disagreement")
        except dual.Refusal as e:
            if retained:raise RuntimeError("pinned_verifier_disagreement")
            replay={"status":"refused","error":str(e),**e.details}
    return {"id":sid,"perturbed_problem_sha256":psha,"candidate_certificate_sha256":candidate_hash,"changes":witnesses,
            "proof_status":"retained_optimality" if retained else "candidate_certificate_invalid" if feasible else "fixed_assignment_infeasible",
            "fixed_assignment_feasible":feasible,"candidate_dual_feasible":dual_feasible,"primal_objective":primal,
            "primal_cost_change":primal-base["primal_objective"] if feasible else None,
            "candidate_dual_objective":candidate_dual,
            "certified_lower_bound":candidate_dual if dual_feasible else None,"duality_gap_if_both_feasible":gap,
            "allowed_edge_checks":allowed,"forbidden_edges":forbidden,"edge_slacks":slacks,"dual_violations":violations,
            "chosen_forbidden_edges":chosen_forbidden,"chosen_nontight_edges":chosen_nontight,
            "capacity_usage_unchanged":True,"resource_complementarity_unchanged":True,
            "pinned_verifier_replay":replay,
            "suboptimality_proven":False,"problem_infeasibility_proven":False,"canonical_tie_certified":False,"uniqueness_certified":False}

def run(req):
    keys(req,("operation","problem","certificate","scenarios"))
    if req["operation"]!="cost_sensitivity":reject()
    problem,cert=req["problem"],req["certificate"]
    # Original exact V3-B verifier checks baseline proof before any perturbation.
    try:base=dual.verify(problem,cert)
    except dual.Refusal:reject("baseline_certificate_invalid")
    ss=req["scenarios"]
    if type(ss) is not list or not 1<=len(ss)<=16:reject("scenario_limit")
    result=[];seen=set()
    for scenario in ss:
        row=analyze(problem,cert,base,scenario)
        if row["id"] in seen:reject("duplicate_scenario_id")
        seen.add(row["id"]);result.append(row)
    if sha(problem)!=base["problem_sha256"] or sha(cert)!=base["certificate_sha256"]:raise RuntimeError("baseline_mutation")
    return {"schema":"aq06.cost-edge-certificate-sensitivity.v1","baseline":base,"scenarios":result,
            "selected_scenario":None,"applied":False,
            "meaning":"each synthetic scenario independently checks original fixed assignment and candidate dual; failed proof is not suboptimality"}

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:reject("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:reject())
        print(canonical(run(req)));return 0
    except Refusal as e:
        print(canonical({"error":str(e)}));return 2
    except (ValueError,TypeError,UnicodeError,RecursionError):
        print('{"error":"invalid_request"}');return 2
    except RuntimeError:
        print('{"error":"internal_inconsistency"}');return 3
if __name__=="__main__":sys.exit(main())
