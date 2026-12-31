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
import hashlib,math
BOUND_KEYS="checks correlation_defined covariance_range_exact difference_exact endpoint_receipts endpoints k_exact possible_relations rho_interval_exact robust_relation schema scope slack_range_exact threshold_crossing_rho_exact threshold_equality_everywhere unit variance_range_exact zero_variance_everywhere zero_variance_possible".split()
def ascii_only(v):
    if isinstance(v,str):need(all(32<=ord(x)<=126 for x in v),"nonascii_receipt")
    elif isinstance(v,list):
        for x in v:ascii_only(x)
    elif isinstance(v,dict):
        for k,x in v.items():ascii_only(k);ascii_only(x)
def sqroot(x):
    a,b=math.isqrt(x.numerator),math.isqrt(x.denominator);need(a*a==x.numerator and b*b==x.denominator,"uncertainty_product_not_exact");return F(a,b)
def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def range_pair(o,expected):
    shape(o,("minimum","maximum"),"range_mismatch");need([rat(o["minimum"]),rat(o["maximum"])]==expected,"range_mismatch")
def projection(o):
    shape(o,BOUND_KEYS,"bounds_schema");need(o["schema"]=="aq08.correlation-bounds-contrast.v1","bounds_schema");ascii_only(o)
    shape(o["checks"],("endpoint_covariance_exact","endpoint_receipts_checks_true","endpoint_relation_exact","endpoint_variance_exact"),"checks_invalid");need(all(x is True for x in o["checks"].values()),"checks_invalid")
    E=o["endpoint_receipts"];P=o["endpoints"];need(isinstance(E,list) and len(E)==2 and isinstance(P,list) and len(P)==2,"endpoint_schema")
    projected=[project(x) for x in E]
    names=projected[0]["measurement_names"];unit=o["unit"]
    d,k=rat(o["difference_exact"]),rat(o["k_exact"]);need(k>=0,"threshold_mismatch")
    need(all(x["unit"]==unit and x["measurement_names"]==names for x in projected),"endpoint_identity")
    need(all(rat(x["difference_exact"])==d and rat(x["k_exact"])==k for x in E) and E[0]["left_value_exact"]==E[1]["left_value_exact"] and E[0]["right_value_exact"]==E[1]["right_value_exact"],"endpoint_identity")
    C=[matrix(x["covariance_receipt"]["covariance_exact"],2) for x in E];u,v=C[0][0][0],C[0][1][1]
    need(C[1][0][0]==u and C[1][1][1]==v,"endpoint_identity")
    uv=sqroot(u*v);defined=uv>0;B=o["rho_interval_exact"];need(o["correlation_defined"] is defined,"rho_invalid")
    if defined:
        shape(B,("lower","upper"),"rho_invalid");rho=[rat(B["lower"]),rat(B["upper"])];need(-1<=rho[0]<=rho[1]<=1,"rho_invalid")
    else:need(B is None,"rho_invalid");rho=[F(0),F(0)]
    cov=[uv*x for x in rho];vv=[u+v-2*x for x in cov];sl=[d*d-k*k*x for x in vv]
    def rel(x):return "above" if x>0 else "below" if x<0 else "equal"
    need(all(C[i][0][1]==cov[i] and rat(E[i]["variance_exact"])==vv[i] and E[i]["margin_vs_threshold"]==rel(sl[i]) for i in range(2)),"endpoint_algebra_mismatch")
    for i,p in enumerate(P):
        shape(p,("bound","covariance_exact","covariance_rank","receipt_sha256","relation","rho_exact","slack_exact","variance_exact"),"endpoint_schema")
        need(p["receipt_sha256"]==hashlib.sha256(canon(E[i]).encode()).hexdigest(),"endpoint_digest_mismatch")
        need(p["bound"]==("lower","upper")[i] and p["relation"]==rel(sl[i]) and p["rho_exact"]==(fmt(rho[i]) if defined else None) and rat(p["covariance_exact"])==cov[i] and rat(p["variance_exact"])==vv[i] and rat(p["slack_exact"])==sl[i] and type(p["covariance_rank"]) is int and p["covariance_rank"]==E[i]["covariance_rank"],"endpoint_witness_mismatch")
    range_pair(o["covariance_range_exact"],cov);range_pair(o["variance_range_exact"],vv[::-1]);range_pair(o["slack_range_exact"],sl)
    possible=[]
    if sl[0]<0:possible.append("below")
    if sl[0]<=0<=sl[1]:possible.append("equal")
    if sl[1]>0:possible.append("above")
    robust=possible[0] if len(possible)==1 else "mixed"
    need(o["possible_relations"]==possible and o["robust_relation"]==robust and o["threshold_equality_everywhere"] is (sl[0]==sl[1]==0) and o["zero_variance_possible"] is (vv[1]==0) and o["zero_variance_everywhere"] is (vv[0]==0),"relation_mismatch")
    slope=2*k*k*uv;cross=rho[0]-sl[0]/slope if slope and sl[0]<=0<=sl[1] else None
    need(o["threshold_crossing_rho_exact"]==(fmt(cross) if cross is not None else None),"crossing_mismatch")
    span=rho[1]-rho[0] if defined else None;lengths=None
    if span:
        if slope:
            below=max(F(0),min(span,-sl[0]/slope));above=span-below;equal=F(0)
        else:below=span if sl[0]<0 else F(0);above=span if sl[0]>0 else F(0);equal=span if sl[0]==0 else F(0)
        lengths={"below":fmt(below),"equal":fmt(equal),"above":fmt(above)}
    return {"schema":"aq18.correlation-interval-projection.v1","unit":unit,"correlation_defined":defined,"rho_span_exact":fmt(span) if span is not None else None,"relation_lengths_exact":lengths,
      "possible_relations":possible,"robust_relation":robust,"threshold_crossing_rho_exact":fmt(cross) if cross is not None else None,"zero_variance_possible":vv[1]==0,"zero_variance_everywhere":vv[0]==0,
      "scope":"Geometric lengths in declared correlation coordinate only; not probabilities. Null relationship lengths for undefined or singleton interval. Selected-field consistency and digest binding, not authenticity or confidence."}
def main():
    try:
        raw=sys.stdin.buffer.read(65537);need(len(raw)<=65536,"input_limit")
        p=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_int=integer,parse_float=bad,parse_constant=bad)
        validate_json(p);result=projection(p);rc=0
    except ValueError as e:result={"error":str(e) if type(e) is ValueError else "invalid_request"};rc=2
    except (TypeError,UnicodeError,RecursionError,ArithmeticError):result={"error":"invalid_request"};rc=2
    print(canon(result));return rc
if __name__=="__main__":sys.exit(main())
