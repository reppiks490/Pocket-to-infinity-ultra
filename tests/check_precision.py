"""Independent high-precision replay of published parameter and error comparisons.

Uses only decimal arithmetic and returned parameter vectors. The polynomial
oracle solves the regression separately on the original x scale.
"""
from decimal import Decimal as D, localcontext
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def load(raw):
    return json.loads(raw,parse_float=D)


def polynomial(x,y,p):
    # The deliberately separate normal-equation oracle uses 70 decimal digits.
    X=[[D(1)]+[v**k for k in range(1,p)] for v in x]
    A=[[sum(row[j]*row[k] for row in X) for k in range(p)]+
       [sum(row[j]*t for row,t in zip(X,y))] for j in range(p)]
    for i in range(p):
        j=max(range(i,p),key=lambda j:abs(A[j][i]))
        A[i],A[j]=A[j],A[i]
        A[i]=[v/A[i][i] for v in A[i]]
        for k in range(p):
            if k!=i:
                A[k]=[u-A[k][i]*v for u,v in zip(A[k],A[i])]
    return [r[-1] for r in A]


def predict(f,b,x):
    if f=="polynomial":
        value=D(0)
        for c in b[::-1]:
            value=value*x+c
        return value
    if f=="saturation":
        return b[0]*(1-(-b[1]*x).exp())
    if f=="power":
        return b[0]*x**b[1]
    if f=="attenuation":
        return (-b[0]*x).exp()/(b[1]+b[2]*x)
    if f=="double_peak":
        return b[0]*(-b[1]*x).exp()+sum(b[j]*(-((x-b[j+1])/b[j+2])**2).exp() for j in (2,5))
    if f=="gaussian":
        return b[0]/b[1]*(-((x-b[2])/b[1])**2/2).exp()
    if f=="triple_decay":
        return sum(b[j]*(-b[j+1]*x).exp() for j in (0,2,4))
    if f=="rational_cubic":
        return (b[0]+b[1]*x+b[2]*x**2+b[3]*x**3)/(1+b[4]*x+b[5]*x**2+b[6]*x**3)
    raise AssertionError(f)


def verify():
    assert __debug__
    raw=subprocess.check_output(["node","--disable-proto=throw","--disallow-code-generation-from-strings",
        "--max-old-space-size=256","tests/lab_science.mjs"],cwd=ROOT,timeout=45)
    js=load(raw)
    source=(ROOT/"orbit/reference/nist-measurements.json").read_bytes()
    data={r["id"]:r for r in load(source)}
    rows=[]
    with localcontext() as ctx:
        ctx.prec=70
        for receipt in js["reports"]:
            r=data[receipt["id"]]
            x=list(map(D,r["x"]))
            y=list(map(D,r["y"]))
            b=list(map(D,receipt["parameters"]))
            c=r["certified"]
            actual=sum((response-predict(r["family"],b,u))**2 for u,response in zip(x,y))
            certified_sse=D(c["sse"])
            relative=None if not certified_sse else abs(actual/certified_sse-1)
            row={"id":r["id"],"start":receipt["start"],"independent_sse":float(actual),
                 "reference_sse":float(certified_sse),"relative_error":float(relative) if relative is not None else None}
            if r["family"]=="polynomial":
                oracle=polynomial(x,y,len(b))
                coeff_diff=max(abs(t/d-1) for t,d in zip(b,oracle))
                assert coeff_diff<D("1e-7")
                assert all(abs(t/D(v)-1)<D("1e-12") for t,v in zip(oracle,c["parameters"]))
                row["relative_to_independent_coefficients"]=float(coeff_diff)
            if relative is None:
                assert actual<D("1e-12")
            elif certified_sse < D("1e-22"):
                assert relative<D("2e-5")
            else:
                assert relative<D("1e-7"),(r["id"],relative)
            rows.append(row)
    assert len(rows)==30 and len({(r["id"],r["start"]) for r in rows})==len(rows)
    return dict(decimal_precision=70,fits=len(rows),independent_polynomial_solves=6,
        numeric_input_sha256=hashlib.sha256(source).hexdigest(),highest_relative_sse=max(
        r["relative_error"] for r in rows if r["relative_error"] is not None),
        scope="Reevaluate returned decimal parameter vectors against the original readings. No adjustment of solver results.",
        rows=rows)


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
