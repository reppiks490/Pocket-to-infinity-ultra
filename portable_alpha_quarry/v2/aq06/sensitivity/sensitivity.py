"""AQ06 exact selected-edge sensitivity, fixed original solver only."""
import hashlib, json, pathlib, sys
PIN_SHA="1ee9f3e7a3233642100efcd1eed388a5708b4885529ea28f7ba0e8ab172fa703"
MAX_BYTES=262144
class DependencyError(Exception): pass
def load_solver():
    try:
        raw=PIN.encode() if "PIN" in globals() else pathlib.Path(__file__).with_name("assignment.py").read_bytes()
    except OSError: raise DependencyError()
    if hashlib.sha256(raw).hexdigest()!=PIN_SHA: raise DependencyError()
    scope={"__name__":"aq06_pinned"}
    exec(compile(raw,"assignment.py","exec"),scope)
    return scope["solve"]
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("invalid_request")
        d[k]=v
    return d
def reject(_): raise ValueError("invalid_request")
def audit(req):
    if type(req) is not dict or set(req)!={"costs"}: raise ValueError()
    a=req["costs"]
    if type(a) is not list or not 1<=len(a)<=10: raise ValueError()
    if any(type(row) is not list or not 1<=len(row)<=10 for row in a): raise ValueError()
    solve=load_solver()
    base=solve(req)
    if base["status"]=="infeasible":
        return {**base,"solver_calls":1}
    exclusions=[]; alternatives=[]
    for i,j in enumerate(base["columns"]):
        b=[row[:] for row in a]; b[i][j]=None
        x=solve({"costs":b})
        e={"excluded":[i,j],**x}
        if x["status"]=="optimal":
            delta=x["cost"]-base["cost"]
            if delta<0: raise AssertionError("exclusion improved minimum")
            e["delta"]=delta
            alternatives.append((x["cost"],x["columns"]))
        exclusions.append(e)
    zero=sum(e.get("delta")==0 for e in exclusions)
    if alternatives:
        cost,columns=min(alternatives)
        second={"cost":cost,"columns":columns,"delta":cost-base["cost"]}
    else: second=None
    return {"status":"optimal","optimal":base,"solver_calls":len(exclusions)+1,"unique_optimum":zero==0,"zero_delta_exclusions":zero,"second_best_different":second,"exclusions":exclusions}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES: raise ValueError()
        req=json.loads(raw.decode(),object_pairs_hook=unique,parse_constant=reject)
        print(json.dumps(audit(req),separators=(",",":")))
        return 0
    except DependencyError:
        print('{"error":"dependency_integrity"}');return 2
    except (ValueError,TypeError,UnicodeError,RecursionError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
