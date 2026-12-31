"""Fixed declared additive contrast-offset × correlation Cartesian robustness."""
import sys,json,hashlib
from fractions import Fraction as F
import bounds
import contrast
import covariance_input as assembly
def need(ok,e):assembly.require(ok,e)
def fmt(x):return assembly.fraction(F(x))
def calculate(q):
    contrast.shape(q,("correlation_request","contrast_offset","range_relationship"))
    need(q["range_relationship"]=="independent_cartesian","cartesian_relationship_required")
    p=q["correlation_request"];o=q["contrast_offset"];contrast.shape(o,("unit","lower","upper"))
    # Actual pinned B validates units, uncertainty, correlation and exact endpoint bridge.
    original=bounds.calc(p)
    need(o["unit"]==original["unit"],"offset_unit_mismatch")
    lo,hi=[assembly.number(o[k]) for k in ("lower","upper")];need(lo<=hi,"offset_bounds_order")
    d,k=F(original["difference_exact"]),F(original["k_exact"])
    Vmin,Vmax=[F(original["variance_range_exact"][k]) for k in ("minimum","maximum")]
    # Square on closed interval is continuous; all extrema lie at endpoints or interior zero.
    candidates=sorted({lo,hi}|({-d} if lo<=-d<=hi else set()))
    marg=[(d+b)**2 for b in candidates];Mmin,Mmax=min(marg),max(marg)
    minimizers=[x for x,m in zip(candidates,marg) if m==Mmin];maximizers=[x for x,m in zip(candidates,marg) if m==Mmax]
    Smin=Mmin-k*k*Vmax;Smax=Mmax-k*k*Vmin
    possible=[]
    if Smin<0:possible.append("below")
    if Smin<=0<=Smax:possible.append("equal")
    if Smax>0:possible.append("above")
    rho=original["rho_interval_exact"]
    def witness(offset,v,r):
        return {"offset_exact":fmt(offset),"adjusted_contrast_exact":fmt(d+offset),"squared_margin_exact":fmt((d+offset)**2),
                "rho_exact":r,"variance_exact":fmt(v),"slack_exact":fmt((d+offset)**2-k*k*v)}
    low=[witness(x,Vmax,rho["lower"] if rho is not None else None) for x in minimizers]
    high=[witness(x,Vmin,rho["upper"] if rho is not None else None) for x in maximizers]
    checks={"pinned_bounds_checks_true":all(original["checks"].values()),
      "variance_endpoint_bounds_agree":F(original["endpoints"][0]["variance_exact"])==Vmax and F(original["endpoints"][1]["variance_exact"])==Vmin,
      "squared_margin_extrema_exact":Mmin==((0) if lo<=-d<=hi else min((d+lo)**2,(d+hi)**2)) and Mmax==max((d+lo)**2,(d+hi)**2),
      "min_max_witness_exact":all(F(w["slack_exact"])==Smin for w in low) and all(F(w["slack_exact"])==Smax for w in high),
      "range_order":Mmin<=Mmax and Vmin<=Vmax and Smin<=Smax}
    need(all(checks.values()),"cartesian_invariant")
    return {"schema":"aq08.bias-correlation-cartesian.v1","unit":original["unit"],"range_relationship":"independent_cartesian",
      "offset_definition":"signed additive offset applied to nominal left-minus-right contrast; fixed declared uncertainty unchanged",
      "offset_range_exact":{"lower":fmt(lo),"upper":fmt(hi)},"adjusted_contrast_range_exact":{"lower":fmt(d+lo),"upper":fmt(d+hi)},
      "nominal_difference_exact":fmt(d),"k_exact":fmt(k),"squared_margin_range_exact":{"minimum":fmt(Mmin),"maximum":fmt(Mmax)},
      "minimizing_offset_exact":[fmt(x) for x in minimizers],"maximizing_offset_exact":[fmt(x) for x in maximizers],
      "zero_margin_possible":Mmin==0,"zero_margin_everywhere":Mmax==0,
      "variance_range_exact":original["variance_range_exact"],"zero_variance_possible":original["zero_variance_possible"],"zero_variance_everywhere":original["zero_variance_everywhere"],
      "slack_range_exact":{"minimum":fmt(Smin),"maximum":fmt(Smax)},"possible_relations":possible,"robust_relation":possible[0] if len(possible)==1 else "mixed",
      "threshold_equality_everywhere":Smin==Smax==0,"minimum_slack_witnesses":low,"maximum_slack_witnesses":high,"checks":checks,
      "correlation_bounds_receipt":original,"correlation_bounds_receipt_sha256":hashlib.sha256(json.dumps(original,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
      "scope":"Caller explicitly supplied independent Cartesian parameter ranges (not statistical independence), fixed exact synthetic contrast and uncertainty. Continuous squared-margin/affine variance ranges imply attainable intermediate slack via continuity, not a specific rational equality-point witness. No inferred offset, correlation, probability, confidence, actual measurement, decision advice or calibration."}
def main():
    try:
        raw=sys.stdin.buffer.read(65537);need(len(raw)<=65536,"input_limit")
        q=json.loads(raw.decode("utf-8"),object_pairs_hook=assembly.unique,parse_constant=assembly.bad)
        print(json.dumps(calculate(q),sort_keys=True,separators=(",",":"),allow_nan=False));return 0
    except (ValueError,UnicodeError,RecursionError,ArithmeticError,TypeError) as e:
        print(json.dumps({"error":str(e)},separators=(",",":")));return 2
if __name__=="__main__":sys.exit(main())
