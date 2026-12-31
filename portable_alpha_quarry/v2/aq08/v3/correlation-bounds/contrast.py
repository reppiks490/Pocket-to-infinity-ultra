"""Fixed coherent-SI two-measurement contrast with declared deterministic threshold."""
import sys,json
from fractions import Fraction
import covariance_input as assembly
import uncertainty as scalar
import multi as matrix
UNITS=("m","kg","s","A","K","mol","cd")
def need(ok,code):assembly.require(ok,code)
def shape(o,keys):need(isinstance(o,dict) and set(o)==set(keys),"request_shape")
def calculation(q):
    shape(q,("left","right","correlation","k"))
    l,r=q["left"],q["right"]
    for x in (l,r):
        shape(x,("name","unit","value","standard_uncertainty"))
        need(x["name"] not in ("contrast","left_value","right_value"),"reserved_name")
    need(l["unit"]==r["unit"],"unit_mismatch")
    unit=l["unit"];need(unit in UNITS+("1",),"unsupported_unit")
    dim=[int(unit==u) for u in UNITS];z=[0]*7
    a,b=[assembly.number(x["value"]) for x in (l,r)]
    u,v=[assembly.number(x["standard_uncertainty"]) for x in (l,r)]
    need(u>=0 and v>=0,"negative_standard_uncertainty")
    k=assembly.number(q["k"]);need(k>=0,"negative_k")
    inp=[{"name":x["name"],"dimension":dim,"standard_uncertainty":x["standard_uncertainty"]} for x in (l,r)]
    outputs=[{"name":name,"dimension":dim,"sensitivities":[{"value":x,"dimension":z} for x in coeffs]} for name,coeffs in (("left_value",("1","0")),("right_value",("0","1")),("contrast",("1","-1")))]
    rho=q["correlation"]
    receipt=assembly.calculate({"inputs":inp,"outputs":outputs,"correlations":[["1" if u else None,rho],[rho,"1" if v else None]]})
    mr=receipt["multi_request"];need(mr is not None,"covariance_precision_bridge_refused")
    m=matrix.calculate(mr)
    sr=scalar.calculate({"output_dimension":dim,"inputs":[{"name":x["name"],"dimension":dim,"sensitivity":s,"sensitivity_dimension":z} for x,s in zip(inp,("1","-1"))],"covariance":mr["covariance"]})
    c=[[Fraction(y) for y in row] for row in receipt["covariance_exact"]]
    variance=Fraction(sr["variance_exact"]);delta=a-b
    margin2=delta*delta;threshold2=k*k*variance
    relation="above" if margin2>threshold2 else "below" if margin2<threshold2 else "equal"
    checks={"scalar_multi_variance_agree":variance==Fraction(m["covariance_exact"][2][2]),
            "direct_variance_agrees":variance==c[0][0]+c[1][1]-2*c[0][1],
            "signed_contributions_conserved":sum(Fraction(x["variance_exact"]) for x in sr["diagonal_contributions"]+sr["pair_contributions"])==variance,
            "rank_agrees":sr["covariance_rank"]==receipt["covariance_rank"]==m["input_covariance_rank"]}
    need(all(checks.values()),"cross_receipt_mismatch")
    f=assembly.fraction
    return {"schema":"aq08.two-measurement-contrast.v1","unit":unit,"output_dimension":dim,"variance_dimension":[2*x for x in dim],"measurement_names":[l["name"],r["name"]],
        "left_value_exact":f(a),"right_value_exact":f(b),"difference_exact":f(delta),"difference_order":"left_minus_right","difference_sign":"positive" if delta>0 else "negative" if delta<0 else "zero",
        "k_exact":f(k),"variance_exact":f(variance),"standard_uncertainty_decimal_34sig":sr["standard_uncertainty_decimal_34sig"],"zero_variance":variance==0,
        "margin_squared_exact":f(margin2),"threshold_squared_exact":f(threshold2),"margin_vs_threshold":relation,"covariance_rank":receipt["covariance_rank"],
        "diagonal_contributions":sr["diagonal_contributions"],"pair_contributions":sr["pair_contributions"],"covariance_receipt":receipt,"matrix_receipt":m,"checks":checks,
        "scope":"Exact descriptive linear contrast, explicit coherent SI measurements and caller-declared uncertainty/correlation; deterministic k threshold only, no probability, confidence level, coverage, calibration, source truth, or decision recommendation."}
def main():
    try:
        raw=sys.stdin.buffer.read(65537);need(len(raw)<=65536,"input_limit")
        q=json.loads(raw.decode("utf-8"),object_pairs_hook=assembly.unique,parse_constant=assembly.bad)
        print(json.dumps(calculation(q),sort_keys=True,allow_nan=False,separators=(",",":")));return 0
    except (ValueError,UnicodeError,RecursionError,ArithmeticError,TypeError) as e:
        print(json.dumps({"error":str(e)},separators=(",",":")));return 2
if __name__=="__main__":sys.exit(main())
