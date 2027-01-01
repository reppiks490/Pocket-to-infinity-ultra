"""Exact linear-functional determinacy for sparse formal polynomial coefficients."""
import json,sys
from fractions import Fraction as F
from polynomial_calculus import load,parse,bounds
from calculus_display import settings,cell,project,reconcile
STATES=("absent","null","blank","invalid","observed")
def sparse(d):
    if not isinstance(d,dict) or set(d)!={"coefficients","bounds","places","mode"}:raise ValueError("schema")
    p,m=d["places"],d["mode"];settings(p,m);a,b=bounds(d["bounds"])
    raw=d["coefficients"]
    if not isinstance(raw,list) or not 1<=len(raw)<=32:raise ValueError("1–32 coefficient records")
    records=[];c=[];counts=dict.fromkeys(STATES,0)
    for i,r in enumerate(raw):
        if not isinstance(r,dict) or set(r)-{"value"}:raise ValueError("coefficient record")
        v=r.get("value");n=None
        if "value" not in r:s="absent"
        elif v is None:s="null"
        elif isinstance(v,str) and not v.strip():s="blank"
        else:
            try:n=parse(v);s="observed"
            except ValueError:s="invalid"
        counts[s]+=1;c.append(n);records.append(dict(degree=i,present="value" in r,raw=v,state=s,coefficient=str(n) if n is not None else None))
    coefficients=[str(x) if x is not None else None for x in c]
    dc=[str(i*x) if x is not None else None for i,x in enumerate(c) if i] or ["0"]
    pc=["0"]+[str(x/(i+1)) if x is not None else None for i,x in enumerate(c)]
    weights={"value_at_start":[a**i for i in range(len(c))],"value_at_end":[b**i for i in range(len(c))],"derivative_at_start":[i*a**(i-1) if i else F(0) for i in range(len(c))],"derivative_at_end":[i*b**(i-1) if i else F(0) for i in range(len(c))],"signed_integral":[(b**(i+1)-a**(i+1))/(i+1) for i in range(len(c))]}
    q={};full={};integral_terms=[]
    for k,ws in weights.items():
        terms=[w*x if x is not None else F(0) if w==0 else None for x,w in zip(c,ws)]
        known=sum((v for v in terms if v is not None),F(0));unknown=[i for i,v in enumerate(terms) if v is None];value=str(known) if not unknown else None
        q[k]=dict(known_subtotal=str(known),full=value,unknown_influential_degrees=unknown,required_nonzero_weights=sum(w!=0 for w in ws));full[k]=value
        if k=="signed_integral":integral_terms=[dict(degree=i,weight=str(ws[i]),exact=str(v) if v is not None else None,display=cell(str(v),p,m) if v is not None else None) for i,v in enumerate(terms)]
    out=project(dict(coefficients=coefficients,derivative=dc,primitive_zero_constant=pc,bounds=[str(a),str(b)],**full,scope="Formal sparse polynomial; unknown coefficients are not assigned values, zero functional weights alone eliminate their influence."),p,m)
    out.update(input_records=records,counts=counts,functionals=q,integral_terms=integral_terms,integral_reconciliation=reconcile([x["exact"] for x in integral_terms],p,m,full["signed_integral"]))
    return out
def main():
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
