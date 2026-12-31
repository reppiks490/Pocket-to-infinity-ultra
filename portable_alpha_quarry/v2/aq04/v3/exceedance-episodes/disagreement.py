"""Exact common-constant-support disagreement moments, fixed AQ04 paired companion."""
import json,sys,hashlib
from fractions import Fraction as F
from decimal import Decimal,InvalidOperation
import paired
import duration_weighted as dwelling
import duration_rollup as retained
def need(ok,reason):dwelling.require(ok,reason)
def sum_state(rows):return [sum(x[i] for x in rows) for i in range(4)]
def emit(st,ref):
    c,pos,neg,sq=st;sig=pos-neg;ab=pos+neg
    need(c==ref["common_seconds"] and sig==F(ref["difference_value_seconds"]),"paired_receipt_mismatch")
    need(pos>=0 and neg>=0 and sq>=0 and (not c or ab*ab<=sq*c),"moment_invariant")
    cancel=ab-abs(sig)
    return {"common_seconds":c,"positive_difference_integral":str(pos),"negative_difference_magnitude_integral":str(neg),"signed_integral":str(sig),"absolute_integral":str(ab),"squared_integral":str(sq),"mae":str(ab/c) if c else None,"mse":str(sq/c) if c else None,"cancellation_integral":str(cancel),"cancellation_fraction":str(cancel/ab) if ab else None,"opposite_signs_present":bool(pos and neg)}
def calculate(q):
    # Upstream fixed implementation validates all input, bounds, exact support and moments.
    original=paired.paired(q);a,b=dwelling.instant(q["start"]),dwelling.instant(q["end"]);w=q["target_seconds"];W=q["rollup_seconds"]
    l,r=paired.parse_side(q["left"],"left",a,b),paired.parse_side(q["right"],"right",a,b)
    st=[[0,F(0),F(0),F(0)] for _ in original["bins"]];i=j=0
    # Two-pointer intersection only, split at already-declared target bin boundaries.
    while i<len(l) and j<len(r):
        la,lb,lv=l[i];ra,rb,rv=r[j];x,y=max(la,ra),min(lb,rb)
        if x<y:
            delta=dwelling.exact(lv)-dwelling.exact(rv);abs_delta=abs(delta)
            while x<y:
                k=(x-a)//w;z=min(y,a+(k+1)*w);n=z-x
                st[k][0]+=n
                st[k][1]+=max(delta,F(0))*n
                st[k][2]+=max(-delta,F(0))*n
                st[k][3]+=delta*delta*n
                x=z
        if lb<=rb:i+=1
        if rb<=lb:j+=1
    bins=[{"start":ref["start"],"end":ref["end"],**emit(row,ref)} for row,ref in zip(st,original["bins"])]
    total=sum_state(st);summary=emit(total,original["summary"]);roll=None
    checks={"paired_signed_and_support_per_bin_exact":True,"paired_signed_and_support_total_exact":True,"absolute_moment_conserved":sum((F(x["absolute_integral"]) for x in bins),F(0))==F(summary["absolute_integral"]),"squared_moment_conserved":sum((F(x["squared_integral"]) for x in bins),F(0))==F(summary["squared_integral"]),"positive_negative_conserved":all(sum((F(x[k]) for x in bins),F(0))==F(summary[k]) for k in ("positive_difference_integral","negative_difference_magnitude_integral"))}
    if W is not None:
        f=W//w;group=[sum_state(st[i:i+f]) for i in range(0,len(st),f)]
        rbins=[{"start":ref["start"],"end":ref["end"],**emit(row,ref)} for row,ref in zip(group,original["rollup"]["bins"])]
        checks["rollup_moments_exact"]=sum_state(group)==total and all(sum((F(x[k]) for x in rbins),F(0))==F(summary[k]) for k in ("absolute_integral","squared_integral","signed_integral"))
        roll={"target_seconds":W,"bins":rbins}
    need(all(checks.values()),"conservation_failure")
    canonical=json.dumps(original,sort_keys=True,separators=(",",":")).encode()
    return {"schema":"aq04.common-support-disagreement.v1","unit":original["unit"],"value_semantics":"constant","target_seconds":w,"paired_receipt_sha256":hashlib.sha256(canonical).hexdigest(),"paired_receipt":original,
            "bins":bins,"summary":summary,"rollup":roll,"checks":checks,
            "scope":"Absolute and squared pointwise disagreement integrated only over explicitly paired constant support. Signed cancellation is descriptive; MAE/MSE use common known support duration only. No observation weighting, interpolation, inference, uncertainty or prediction claims."}
def main():
    def emit(x,rc):print(json.dumps(x,sort_keys=True,separators=(",",":")));return rc
    try:
        raw=sys.stdin.buffer.read(paired.MAX_INPUT+1);need(len(raw)<=paired.MAX_INPUT,"input_limit")
        q=json.loads(raw.decode("utf-8"),parse_float=Decimal,object_pairs_hook=dwelling.unique,parse_constant=lambda _:(_ for _ in ()).throw(dwelling.Refusal("nonfinite")))
        return emit(calculate(q),0)
    except (dwelling.Refusal,retained.Refusal) as e:return emit({"error":str(e)},2)
    except (ValueError,TypeError,UnicodeError,RecursionError,InvalidOperation,OverflowError):return emit({"error":"invalid_request"},2)
if __name__=="__main__":sys.exit(main())
