"""Fixed AQ08 contrast projection, exact fractions, no source authenticity inference."""
import json,re,sys
from fractions import Fraction as F
TOP="checks covariance_rank covariance_receipt diagonal_contributions difference_exact difference_order difference_sign k_exact left_value_exact margin_squared_exact margin_vs_threshold matrix_receipt measurement_names output_dimension pair_contributions right_value_exact schema scope standard_uncertainty_decimal_34sig threshold_squared_exact unit variance_dimension variance_exact zero_variance".split()
UNITS=("m","kg","s","A","K","mol","cd","1")
def need(ok,e): 
    if not ok:raise ValueError(e)
def shape(o,keys,e):need(isinstance(o,dict) and set(o)==set(keys),e)
def rat(s):
    need(isinstance(s,str) and len(s)<=160 and re.fullmatch(r"-?(?:0|[1-9][0-9]*)/[1-9][0-9]*",s) is not None,"rational_invalid")
    v=F(s);need(fmt(v)==s,"rational_noncanonical");return v
def fmt(v):v=F(v);return str(v.numerator)+"/"+str(v.denominator)
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate_json_key");d[k]=v
    return d
def bad(_):raise ValueError("invalid_request")
def integer(s):
    need(len(s.lstrip("-"))<=16 and abs(int(s))<=9007199254740991,"invalid_request")
    return int(s)
def dims(x,d):return isinstance(x,list) and len(x)==7 and all(type(a) is int and a==b for a,b in zip(x,d))
def matrix(o,n):
    need(isinstance(o,list) and len(o)==n and all(isinstance(r,list) and len(r)==n for r in o),"matrix_shape")
    return [[rat(v) for v in r] for r in o]
def validate_json(x,depth=0):
    need(depth<=32,"invalid_request")
    if isinstance(x,str):need(not any(0xD800<=ord(ch)<=0xDFFF for ch in x),"invalid_request")
    elif isinstance(x,list):
        for a in x:validate_json(a,depth+1)
    elif isinstance(x,dict):
        for k,v in x.items():validate_json(k,depth+1);validate_json(v,depth+1)
def project(o):
    shape(o,TOP,"receipt_schema");need(o["schema"]=="aq08.two-measurement-contrast.v1" and o["difference_order"]=="left_minus_right","receipt_schema")
    names=o["measurement_names"];need(isinstance(names,list) and len(names)==2 and all(isinstance(x,str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}",x) for x in names) and names[0]!=names[1],"name_invalid")
    unit=o["unit"];need(unit in UNITS,"unit_invalid")
    dim=[int(unit==u) for u in UNITS[:7]];need(dims(o["output_dimension"],dim) and dims(o["variance_dimension"],[2*x for x in dim]),"dimension_mismatch")
    a,b,d,k,v,m,t=[rat(o[x]) for x in ("left_value_exact","right_value_exact","difference_exact","k_exact","variance_exact","margin_squared_exact","threshold_squared_exact")]
    need(d==a-b and o["difference_sign"]==("positive" if d>0 else "negative" if d<0 else "zero"),"difference_mismatch")
    need(k>=0 and v>=0 and m==d*d and t==k*k*v and o["zero_variance"] is (v==0),"threshold_mismatch")
    relation="above" if m>t else "below" if m<t else "equal";need(o["margin_vs_threshold"]==relation,"threshold_mismatch")
    ds,ps=o["diagonal_contributions"],o["pair_contributions"]
    need(isinstance(ds,list) and len(ds)==2 and isinstance(ps,list) and len(ps)==1,"contribution_schema")
    for e in ds:shape(e,("input","variance_exact"),"contribution_schema")
    shape(ps[0],("inputs","variance_exact"),"contribution_schema")
    need([e["input"] for e in ds]==names and ps[0]["inputs"]==names,"contribution_identity")
    u,w,cross=[rat(x["variance_exact"]) for x in ds+ps]
    need(u>=0 and w>=0 and u+w+cross==v,"contribution_mismatch")
    c=-cross/2;need(u*w>=c*c,"covariance_not_psd")
    C=o["covariance_receipt"];M=o["matrix_receipt"]
    need(isinstance(C,dict) and isinstance(M,dict) and C.get("schema")=="aq08.covariance-input.v1" and C.get("input_names")==names and M.get("input_names")==names and M.get("output_names")==["left_value","right_value","contrast"],"receipt_identity")
    need(matrix(C.get("covariance_exact"),2)==[[u,c],[c,w]],"matrix_mismatch")
    need(matrix(M.get("covariance_exact"),3)==[[u,c,u-c],[c,w,c-w],[u-c,c-w,v]],"matrix_mismatch")
    rank=2 if u*w>c*c else 1 if u or w else 0
    need(all(type(x) is int and x==rank for x in (o["covariance_rank"],C.get("covariance_rank"),M.get("input_covariance_rank"),M.get("output_covariance_rank"))),"rank_mismatch")
    shares=[fmt(x/v) for x in (u,w,cross)] if v else None
    return {"schema":"aq18.contrast-projection.v1","unit":unit,"measurement_names":names,"signed_variance_terms_exact":[fmt(x) for x in (u,w,cross)],"signed_variance_shares_exact":shares,"squared_margin_slack_exact":fmt(m-t),"relation":relation,"variance_exact":fmt(v),"covariance_rank":rank,"scope":"Exact selected-field consistency and descriptive signed shares only; zero variance shares undefined. No confidence or authenticity claim."}
def main():
    try:
        raw=sys.stdin.buffer.read(65537);need(len(raw)<=65536,"input_limit")
        p=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_int=integer,parse_float=bad,parse_constant=bad)
        validate_json(p);result=project(p);rc=0
    except ValueError as e:
        result={"error":str(e) if type(e) is ValueError else "invalid_request"};rc=2
    except (TypeError,UnicodeError,RecursionError,ArithmeticError):result={"error":"invalid_request"};rc=2
    print(json.dumps(result,sort_keys=True,separators=(",",":"),ensure_ascii=True));return rc
if __name__=="__main__":sys.exit(main())
