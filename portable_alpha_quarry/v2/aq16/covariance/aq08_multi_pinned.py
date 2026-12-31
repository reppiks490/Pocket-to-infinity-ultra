"""AQ08 V2 multi-output covariance propagation; exact helpers from pinned scalar source."""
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
    if not isinstance(d,dict) or set(d)!={"inputs","outputs","covariance"}:raise Invalid("invalid_input")
    inputs=d["inputs"]; outputs=d["outputs"];cov=d["covariance"]
    if not isinstance(inputs,list) or not 1<=len(inputs)<=NMAX:raise Invalid("input_count")
    if not isinstance(outputs,list) or not 1<=len(outputs)<=8:raise Invalid("output_count")
    names=[];dims=[]
    def name(x,seen):
        if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}",x) or x in seen:raise Invalid("invalid_name")
        return x
    for x in inputs:
        if not isinstance(x,dict) or set(x)!={"name","dimension"}:raise Invalid("invalid_component")
        names.append(name(x["name"],names));dims.append(dim(x["dimension"],16))
    n=len(names);outnames=[];outdims=[];jac=[]
    for y in outputs:
        if not isinstance(y,dict) or set(y)!={"name","dimension","sensitivities"}:raise Invalid("invalid_output")
        outnames.append(name(y["name"],outnames));yd=dim(y["dimension"],16);outdims.append(yd)
        ss=y["sensitivities"]
        if not isinstance(ss,list) or len(ss)!=n:raise Invalid("jacobian_shape")
        row=[]
        for u,di in zip(ss,dims):
            if not isinstance(u,dict) or set(u)!={"value","dimension"}:raise Invalid("invalid_sensitivity")
            if dim(u["dimension"],32)!=tuple(a-b for a,b in zip(yd,di)):raise Invalid("dimension_mismatch")
            row.append(exact(u["value"]))
        jac.append(row)
    if not isinstance(cov,list) or len(cov)!=n or any(not isinstance(r,list) or len(r)!=n for r in cov):raise Invalid("covariance_shape")
    c=[[exact(v) for v in row] for row in cov]
    if any(c[i][k]!=c[k][i] for i in range(n) for k in range(i)):raise Invalid("covariance_asymmetric")
    rank=psd(c)
    # Multiply J*C first, then J^T, with exact fractions.
    jc=[[sum((j[i]*c[i][k] for i in range(n)),F.Fraction()) for k in range(n)] for j in jac]
    result=[[sum((a[k]*b[k] for k in range(n)),F.Fraction()) for b in jac] for a in jc]
    m=len(jac)
    assert all(result[i][k]==result[k][i] for i in range(m) for k in range(m))
    outrank=psd(result)
    assert outrank<=rank
    return {"input_names":names,"output_names":outnames,"output_dimensions":[list(v) for v in outdims],
            "covariance_exact":[[rq(v) for v in row] for row in result],
            "covariance_dimensions":[[[a+b for a,b in zip(di,dj)] for dj in outdims] for di in outdims],
            "input_covariance_psd":True,"input_covariance_rank":rank,"output_covariance_psd":True,"output_covariance_rank":outrank,
            "standard_uncertainties_decimal_34sig":[sqrt(result[i][i]) for i in range(m)],
            "scope":"First-order multi-output propagation only; coherent SI numerical inputs and caller-provided sensitivity rows, no coverage, model validity or calibration claim."}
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
