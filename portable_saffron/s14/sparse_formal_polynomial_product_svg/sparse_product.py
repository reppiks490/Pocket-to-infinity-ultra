"""Sparse formal polynomial product coefficient coverage, no imputation."""
import json,sys
from fractions import Fraction as F
from polynomial_product import parse,load
from product_display import settings,cell
STATES=("absent","null","blank","invalid","observed")
def side(obj,name):
    if not isinstance(obj,dict) or set(obj)!={"length","values"}:raise ValueError("length/values required")
    n,vals=obj["length"],obj["values"]
    if type(n)is not int or not 1<=n<=32 or not isinstance(vals,dict) or set(vals)-{str(i) for i in range(n)}:raise ValueError("invalid declared indices")
    records=[];known={};counts=dict.fromkeys(STATES,0)
    for i in range(n):
        k=str(i);v=vals.get(k)
        if k not in vals:s="absent"
        elif v is None:s="null"
        elif isinstance(v,str) and not v.strip():s="blank"
        else:
            try:known[i]=parse(v);s="observed"
            except ValueError:s="invalid"
        counts[s]+=1
        records.append({"side":name,"degree":i,"present":k in vals,"raw":v,"state":s,"exact":str(known[i]) if i in known else None})
    return n,records,known,counts
def sparse(d):
    if not isinstance(d,dict) or set(d)!={"left","right","places","mode"}:raise ValueError("invalid input")
    p,m=d["places"],d["mode"];settings(p,m)
    na,ra,a,ca=side(d["left"],"left");nb,rb,b,cb=side(d["right"],"right")
    out=[]
    for k in range(na+nb-1):
        pairs=[(i,k-i) for i in range(na) if 0<=k-i<nb]
        terms=[a[i]*b[j] for i,j in pairs if i in a and j in b]
        partial=sum(terms,F(0));complete=len(terms)==len(pairs)
        out.append({"degree":k,"required_terms":len(pairs),"observed_terms":len(terms),"missing_terms":len(pairs)-len(terms),"known_sum":str(partial) if terms else None,"full":cell(partial,p,m) if complete else None,"complete":complete})
    complete=len(a)==na and len(b)==nb
    return {"left_length":na,"right_length":nb,"left_counts":ca,"right_counts":cb,"input_records":ra+rb,"coefficient_count":len(out),"complete":complete,"complete_coefficient_count":sum(x["complete"] for x in out),"required_terms":na*nb,"observed_terms":len(a)*len(b),"places":p,"mode":m,"coefficients":out,"full_degree":next((r["degree"] for r in reversed(out) if F(r["full"]["exact"])),None) if complete else None,"scope":"Known sums use only product terms with both coefficients observed; no missing coefficient inferred zero; full coefficient only if all pairs observed."}
def main():
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
