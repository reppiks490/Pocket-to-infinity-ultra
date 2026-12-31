"""Bounded exhaustive independent certificates for synthetic unit-demand assignments."""
import hashlib,itertools,json,sys
from capacitated import solve
MAX_BYTES=262144
MAX_ENUM=65536

def reject(_=None):
    raise ValueError("invalid_request")

def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:reject()
        d[k]=v
    return d

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)

def sha(obj):
    return hashlib.sha256(canonical(obj).encode("ascii")).hexdigest()

def exact_keys(obj,keys):
    if type(obj) is not dict or set(obj)!=set(keys):reject()

def integer(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:reject()
    return v

def validate(p):
    exact_keys(p,("costs","capacities"))
    a,c=p["costs"],p["capacities"]
    if type(c) is not list or not 1<=len(c)<=8:reject()
    for v in c:integer(v,0,12)
    if sum(c)>16:reject()
    if type(a) is not list or not 1<=len(a)<=12:reject()
    for row in a:
        if type(row) is not list or len(row)!=len(c):reject()
        for v in row:
            if v is not None:integer(v,-10**9,10**9)
    if len(c)**len(a)>MAX_ENUM:reject()
    return a,c

def hall(a,c):
    n,m=len(a),len(c)
    for mask in range(1,1<<n):
        rows=[i for i in range(n) if mask>>i&1]
        cols=[j for j in range(m) if any(a[i][j] is not None for i in rows)]
        capacity=sum(c[j] for j in cols)
        if capacity<len(rows):
            return {"rows":rows,"neighbor_columns":cols,"neighbor_capacity":capacity,"deficiency":len(rows)-capacity}
    raise RuntimeError("internal_hall_inconsistency")

def exhaustive(p):
    """Certificate truth is independent of DP: enumerate every Cartesian tuple."""
    a,c=validate(p)
    n,m=len(a),len(c)
    minimum=None;chosen=None;feasible=ties=0
    for cols in itertools.product(range(m),repeat=n):
        if any(cols.count(j)>c[j] for j in range(m)):continue
        values=[a[i][j] for i,j in enumerate(cols)]
        if any(v is None for v in values):continue
        feasible+=1;cost=sum(values)
        if minimum is None or cost<minimum:
            minimum=cost;chosen=cols;ties=1
        elif cost==minimum:
            ties+=1
    result={"schema":"aq06.exhaustive-certificate.v1","problem_sha256":sha(p),"search_count":m**n,
            "feasible_count":feasible,"optimal_count":ties,"status":"optimal" if feasible else "infeasible",
            "optimum_cost":minimum,"canonical_columns":list(chosen) if chosen is not None else None,
            "hall_witness":None if feasible else hall(a,c)}
    return result

def certify(p):
    cert=exhaustive(p)
    solved=solve(p)
    if cert["status"]=="optimal":
        cols=cert["canonical_columns"];capacities=p["capacities"]
        used=[cols.count(j) for j in range(len(capacities))]
        expected={"status":"optimal","cost":cert["optimum_cost"],"columns":cols,"used_capacities":used,
                  "remaining_capacities":[c-u for c,u in zip(capacities,used)]}
    else:
        expected={"status":"infeasible","witness":cert["hall_witness"]}
    if canonical(solved)!=canonical(expected):raise RuntimeError("solver_certificate_mismatch")
    return cert

def verify(p,cert):
    # Byte-equivalent canonical JSON also rejects bool/int equivalence and extra/missing fields.
    if canonical(cert)!=canonical(exhaustive(p)):reject()
    return {"valid":True}

def compare(p,changes):
    _,c=validate(p)
    if type(changes) is not list or not 1<=len(changes)<=8:reject()
    seen=set()
    for change in changes:
        exact_keys(change,("column","new_capacity"))
        j=integer(change["column"],0,len(c)-1);val=integer(change["new_capacity"],0,12)
        if (j,val) in seen:reject()
        seen.add((j,val))
        if sum(c)-c[j]+val>16:reject()
    baseline=certify(p)
    scenarios=[]
    for change in changes:
        j,val=change["column"],change["new_capacity"]
        cap=c.copy();cap[j]=val
        altered={"costs":p["costs"],"capacities":cap}
        cert=certify(altered)
        delta=cert["optimum_cost"]-baseline["optimum_cost"] if baseline["status"]==cert["status"]=="optimal" else None
        scenarios.append({"column":j,"old_capacity":c[j],"new_capacity":val,"capacities":cap,
                          "status_transition":[baseline["status"],cert["status"]],"cost_delta":delta,"certificate":cert})
    return {"schema":"aq06.capacity-what-if.v1","baseline":baseline,"scenarios":scenarios}

def run(req):
    if type(req) is not dict:reject()
    op=req.get("operation")
    if op=="certify":
        exact_keys(req,("operation","problem"));return certify(req["problem"])
    if op=="verify":
        exact_keys(req,("operation","problem","certificate"));return verify(req["problem"],req["certificate"])
    if op=="compare":
        exact_keys(req,("operation","problem","perturbations"));return compare(req["problem"],req["perturbations"])
    reject()

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:reject()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
        print(canonical(run(req)));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError):
        print('{"error":"invalid_request"}');return 2
    except RuntimeError:
        print('{"error":"internal_inconsistency"}');return 3
if __name__=="__main__":sys.exit(main())
