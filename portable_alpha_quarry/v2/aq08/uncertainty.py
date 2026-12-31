"""AQ08 V2: exact covariance-aware scalar linear uncertainty budget."""
import decimal as D, fractions as F, json, re, sys
NMAX=16
BMAX=65536
class Invalid(ValueError):pass
def exact(x):
    if not isinstance(x,str) or not re.fullmatch(r"[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|\.[0-9]{1,12})",x):raise Invalid("invalid_decimal")
    return F.Fraction(x)
def dim(x,limit):
    if not isinstance(x,list) or len(x)!=7 or any(type(v)!=int or abs(v)>limit for v in x):raise Invalid("invalid_dimension")
    return tuple(x)
def rq(x):return str(x.numerator)+"/"+str(x.denominator)
def sqrt(x):
    with D.localcontext() as c:
        c.prec=70
        q=(D.Decimal(x.numerator)/D.Decimal(x.denominator)).sqrt()
        c.prec=34
        return str(+q)
def psd(c):
    # Exact symmetric Schur complements. A zero PSD pivot requires a zero residual row.
    m=[r[:] for r in c]; n=len(m);rank=0
    for i in range(n):
        pivot=m[i][i]
        if pivot<0:raise Invalid("covariance_not_psd")
        if pivot==0:
            if any(m[i][j]!=0 for j in range(i+1,n)):raise Invalid("covariance_not_psd")
            continue
        rank+=1
        for j in range(i+1,n):
            for k in range(j,n):
                z=m[j][k]-m[j][i]*m[k][i]/pivot
                m[j][k]=m[k][j]=z
    return rank
def calculate(d):
    if not isinstance(d,dict) or set(d)!={"output_dimension","inputs","covariance"}:raise Invalid("invalid_input")
    output=dim(d["output_dimension"],16);inputs=d["inputs"];cov=d["covariance"]
    if not isinstance(inputs,list) or not 1<=len(inputs)<=NMAX:raise Invalid("input_count")
    names=[]; dims=[];j=[]
    for x in inputs:
        if not isinstance(x,dict) or set(x)!={"name","dimension","sensitivity","sensitivity_dimension"}:raise Invalid("invalid_component")
        name=x["name"]
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}",name) or name in names:raise Invalid("invalid_name")
        names.append(name);di=dim(x["dimension"],16);dims.append(di)
        if dim(x["sensitivity_dimension"],32)!=tuple(a-b for a,b in zip(output,di)):raise Invalid("dimension_mismatch")
        j.append(exact(x["sensitivity"]))
    n=len(j)
    if not isinstance(cov,list) or len(cov)!=n or any(not isinstance(r,list) or len(r)!=n for r in cov):raise Invalid("covariance_shape")
    c=[[exact(v) for v in row] for row in cov]
    if any(c[i][k]!=c[k][i] for i in range(n) for k in range(i)):raise Invalid("covariance_asymmetric")
    rank=psd(c)
    diag=[j[i]*j[i]*c[i][i] for i in range(n)]
    cross=[(i,k,2*j[i]*j[k]*c[i][k]) for i in range(n) for k in range(i+1,n)]
    variance=sum(diag)+sum(v for _,_,v in cross)
    assert variance>=0
    return {"covariance_psd":True,"covariance_rank":rank,"output_dimension":list(output),"variance_dimension":[2*v for v in output],"variance_exact":rq(variance),"standard_uncertainty_decimal_34sig":sqrt(variance),
            "diagonal_contributions":[{"input":names[i],"variance_exact":rq(v)} for i,v in enumerate(diag)],
            "pair_contributions":[{"inputs":[names[i],names[k]],"variance_exact":rq(v)} for i,k,v in cross],
            "scope":"First-order scalar propagation only; coherent SI numeric inputs and caller-supplied sensitivities; no coverage, model validity or calibration claim."}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise Invalid("duplicate_json_key")
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(BMAX+1)
        if len(raw)>BMAX:raise Invalid("input_limit")
        obj=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Invalid("nonfinite_json")))
        print(json.dumps(calculate(obj),sort_keys=True,allow_nan=False));return 0
    except (ValueError,UnicodeError,RecursionError) as e:
        print(json.dumps({"error":str(e) if isinstance(e,Invalid) else "invalid_input"}));return 2
if __name__=="__main__":sys.exit(main())
