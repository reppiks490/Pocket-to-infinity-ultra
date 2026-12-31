"""Fixed two-measurement deterministic correlation-interval robustness."""
import sys,json,hashlib
from fractions import Fraction as F
import contrast
import covariance_input as assembly
def need(ok,e):assembly.require(ok,e)
def fmt(x):return assembly.fraction(F(x))
def calc(q):
    contrast.shape(q,("left","right","correlation_bounds","k"))
    for s in ("left","right"):contrast.shape(q[s],("name","unit","value","standard_uncertainty"))
    u,v=[assembly.number(q[s]["standard_uncertainty"]) for s in ("left","right")]
    need(u>=0 and v>=0,"negative_standard_uncertainty")
    B=q["correlation_bounds"]
    if u and v:
        need(B is not None,"defined_correlation_bounds_required");contrast.shape(B,("lower","upper"))
        rho=[assembly.number(B[x]) for x in ("lower","upper")]
        need(all(-1<=x<=1 for x in rho),"correlation_bounds");need(rho[0]<=rho[1],"correlation_bounds_order")
        supplied=[B["lower"],B["upper"]]
    else:
        need(B is None,"zero_uncertainty_requires_null_bounds")
        # rho undefined; covariance exactly zero independently of correlation.
        rho=[F(0),F(0)];supplied=[None,None]
    base={s:q[s] for s in ("left","right","k")}
    receipts=[contrast.calculation(dict(base,correlation=s)) for s in supplied]
    a,b=[assembly.number(q[s]["value"]) for s in ("left","right")];k=assembly.number(q["k"]);d=a-b
    vv=[u*u+v*v-2*u*v*x for x in rho]
    ss=[d*d-k*k*x for x in vv]
    need(vv[0]>=vv[1]>=0 and ss[0]<=ss[1],"affine_monotonic_invariant")
    def relation(s):return "above" if s>0 else "below" if s<0 else "equal"
    checks={"endpoint_variance_exact":all(F(o["variance_exact"])==x for o,x in zip(receipts,vv)),
            "endpoint_covariance_exact":all(F(o["covariance_receipt"]["covariance_exact"][0][1])==u*v*x for o,x in zip(receipts,rho)),
            "endpoint_relation_exact":all(o["margin_vs_threshold"]==relation(x) for o,x in zip(receipts,ss)),
            "endpoint_receipts_checks_true":all(all(o["checks"].values()) for o in receipts)}
    need(all(checks.values()),"endpoint_receipt_mismatch")
    possible=[]
    if ss[0]<0:possible.append("below")
    if ss[0]<=0<=ss[1]:possible.append("equal")
    if ss[1]>0:possible.append("above")
    slope=2*k*k*u*v;cross=None
    if slope and ss[0]<=0<=ss[1]:cross=rho[0]-ss[0]/slope
    if cross is not None:need(rho[0]<=cross<=rho[1] and d*d==k*k*(u*u+v*v-2*u*v*cross),"crossing_invariant")
    def witness(which,o,x,s):
        return {"bound":which,"rho_exact":None if B is None else fmt(x),"variance_exact":o["variance_exact"],"covariance_exact":o["covariance_receipt"]["covariance_exact"][0][1],
                "slack_exact":fmt(s),"relation":o["margin_vs_threshold"],"covariance_rank":o["covariance_rank"],
                "receipt_sha256":hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
    return {"schema":"aq08.correlation-bounds-contrast.v1","unit":receipts[0]["unit"],"difference_exact":fmt(d),"k_exact":fmt(k),
      "rho_interval_exact":{"lower":fmt(rho[0]),"upper":fmt(rho[1])} if B is not None else None,
      "correlation_defined":B is not None,"variance_range_exact":{"minimum":fmt(vv[1]),"maximum":fmt(vv[0])},
      "covariance_range_exact":{"minimum":fmt(u*v*rho[0]),"maximum":fmt(u*v*rho[1])},
      "slack_range_exact":{"minimum":fmt(ss[0]),"maximum":fmt(ss[1])},"possible_relations":possible,
      "robust_relation":possible[0] if len(possible)==1 else "mixed","threshold_crossing_rho_exact":fmt(cross) if cross is not None else None,
      "threshold_equality_everywhere":ss[0]==ss[1]==0,"zero_variance_possible":vv[1]==0,"zero_variance_everywhere":vv[0]==0,
      "endpoints":[witness(which,o,x,s) for which,o,x,s in zip(("lower","upper"),receipts,rho,ss)],
      "endpoint_receipts":receipts,"checks":checks,
      "scope":"Declared closed correlation interval only, fixed exact coherent-SI contrast. Affine endpoint certificate covers feasible mathematical interior without sampling; pinned AQ08 endpoint decimal bridge limits enforced, not an assertion that every interior rational is accepted by its prior decimal parser. Deterministic k threshold only; no estimated correlation, confidence, coverage or decision recommendation."}
def main():
    try:
        raw=sys.stdin.buffer.read(65537);need(len(raw)<=65536,"input_limit")
        q=json.loads(raw.decode("utf-8"),object_pairs_hook=assembly.unique,parse_constant=assembly.bad)
        print(json.dumps(calc(q),sort_keys=True,separators=(",",":"),allow_nan=False));return 0
    except (ValueError,UnicodeError,RecursionError,ArithmeticError,TypeError) as e:
        print(json.dumps({"error":str(e)},separators=(",",":")));return 2
if __name__=="__main__":sys.exit(main())
