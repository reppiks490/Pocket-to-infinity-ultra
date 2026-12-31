"""Independent integer primal/dual objective certificate for bounded synthetic assignment.
No solver invocation, exhaustive search, assignment action, or canonical tie claim.
"""
import hashlib,json,sys
MAX_BYTES=262144
MAX_POTENTIAL=10**12
class Refusal(ValueError):
    def __init__(self,reason="invalid_request",**details):
        super().__init__(reason);self.details=details
def reject(reason="invalid_request",**details):raise Refusal(reason,**details)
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
def vector(x,n,lo,hi):
    if type(x) is not list or len(x)!=n:reject()
    return [integer(v,lo,hi) for v in x]
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def sha(x):
    return hashlib.sha256(canonical(x).encode("ascii")).hexdigest()
def validate(p):
    keys(p,("costs","capacities"));a,c=p["costs"],p["capacities"]
    if type(c) is not list or not 1<=len(c)<=8 or type(a) is not list or not 1<=len(a)<=12:reject()
    c=vector(c,len(c),0,12)
    if sum(c)>16:reject()
    for row in a:
        if type(row) is not list or len(row)!=len(c):reject()
        for v in row:
            if v is not None:integer(v,-10**9,10**9)
    return a,c

def verify(problem,cert):
    a,c=validate(problem);n,m=len(a),len(c)
    keys(cert,("schema","problem_sha256","columns","row_potentials","resource_multipliers","declared_cost"))
    if cert["schema"]!="aq06.integer-primal-dual.v1":reject()
    digest=sha(problem)
    if cert["problem_sha256"]!=digest:reject("problem_binding_mismatch")
    cols=vector(cert["columns"],n,0,m-1)
    y=vector(cert["row_potentials"],n,-MAX_POTENTIAL,MAX_POTENTIAL)
    beta=vector(cert["resource_multipliers"],m,-MAX_POTENTIAL,MAX_POTENTIAL)
    declared=integer(cert["declared_cost"],-n*10**9,n*10**9)
    for j,v in enumerate(beta):
        if v>0:reject("resource_multiplier_sign",column=j)
    used=[0]*m;primal=0
    for i,j in enumerate(cols):
        cost=a[i][j]
        if cost is None:reject("forbidden_primal_edge",row=i,column=j)
        used[j]+=1;primal+=cost
    remaining=[cap-u for cap,u in zip(c,used)]
    for j,r in enumerate(remaining):
        if r<0:reject("capacity_violation",column=j)
    if primal!=declared:reject("declared_cost_mismatch")
    # Min-cost LP dual: row equality potential unrestricted, resource upper-bound
    # multiplier <=0. Forbidden edges have no primal variable/no dual inequality.
    slacks=[];allowed=forbidden=tight=0
    for i,row in enumerate(a):
        sr=[]
        for j,cost in enumerate(row):
            if cost is None:
                forbidden+=1;sr.append(None);continue
            allowed+=1;slack=cost-y[i]-beta[j]
            if slack<0:reject("allowed_edge_dual_violation",row=i,column=j,slack=slack)
            tight+=int(slack==0);sr.append(slack)
        slacks.append(sr)
    for i,j in enumerate(cols):
        if slacks[i][j]!=0:reject("selected_edge_not_tight",row=i,column=j,slack=slacks[i][j])
    for j,v in enumerate(beta):
        if v*remaining[j]!=0:reject("resource_complementarity",column=j,unused_capacity=remaining[j],multiplier=v)
    dual=sum(y)+sum(cap*v for cap,v in zip(c,beta))
    if primal!=dual:reject("objective_gap",primal=primal,dual=dual)
    # Zero duality gap is sufficient: every feasible assignment has objective
    # at least this feasible dual bound. No enumeration or solver is necessary.
    return {"schema":"aq06.integer-primal-dual-verification.v1","status":"optimal_objective_certified",
            "problem_sha256":digest,"certificate_sha256":sha(cert),"rows":n,"resources":m,
            "candidate_tuple_count":m**n,"allowed_edge_checks":allowed,"forbidden_edges":forbidden,"tight_allowed_edges":tight,
            "columns":cols,"used_capacities":used,"remaining_capacities":remaining,
            "row_potentials":y,"resource_multipliers":beta,"edge_slacks":slacks,
            "primal_objective":primal,"dual_objective":dual,"duality_gap":0,
            "selected_edges_tight":True,"resource_complementarity":True,
            "canonical_tie_certified":False,"uniqueness_certified":False,
            "meaning":"bounded synthetic minimization objective proof; no allocation action"}

def run(req):
    keys(req,("operation","problem","certificate"))
    if req["operation"]!="verify_dual":reject()
    return verify(req["problem"],req["certificate"])
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:reject("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:reject())
        print(canonical(run(req)));return 0
    except Refusal as e:
        print(canonical({"error":str(e),**e.details}));return 2
    except (ValueError,TypeError,UnicodeError,RecursionError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
