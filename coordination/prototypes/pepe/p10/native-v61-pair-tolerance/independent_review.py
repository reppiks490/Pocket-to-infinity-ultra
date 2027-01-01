"""Integer cross-product oracle for abstract reference tolerance."""
import random,json
from fractions import Fraction as F
from pair_tolerance import evaluate
rng=random.Random(61);checks=0;count=0
for sample in range(12):
 a=f"{sample%4}/{sample+1}";r=f"{sample%5}/{sample+2}"
 values=[{"reference":"0","candidate":"0"},{"reference":"0","candidate":"1/10"},{"reference":"-100","candidate":"-101"},{"reference":"100","candidate":"101.000000000001"}]+[{"reference":f"{rng.randrange(-10**10,10**10)}/{rng.randrange(1,10**8)}","candidate":f"{rng.randrange(-10**10,10**10)}/{rng.randrange(1,10**8)}"} for _ in range(124)]
 z=evaluate({"pairs":values,"absolute":a,"relative":r});aa,rr=F(a),F(r)
 n_pass=0;maxerr=F(0)
 for i,(v,o) in enumerate(zip(values,z["records"])):
  x,y=F(v["reference"]),F(v["candidate"])
  u,w=x.numerator,x.denominator;v1,w1=y.numerator,y.denominator
  num=v1*w-u*w1;den=w*w1;mag=abs(num)
  # Cross products compare error and both thresholds without using source max().
  absok=mag*aa.denominator<=aa.numerator*den
  relok=mag*rr.denominator<=rr.numerator*abs(u)*w1
  limit_num=aa.numerator*rr.denominator*w-rr.numerator*abs(u)*aa.denominator
  governing="absolute" if limit_num>0 else "relative" if limit_num<0 else "both"
  err=F(mag,den);rel=F(rr.numerator*abs(u),rr.denominator*w)
  limit=aa if limit_num>=0 else rel
  d={"index":i,"reference":str(x),"candidate":str(y),"signed_error":str(F(num,den)),"abs_error":str(err),"relative_error":str(F(mag,abs(u)*w1)) if u else None,"absolute_limit":str(aa),"relative_limit":str(rel),"limit":str(limit),"margin":str(limit-err),"within":absok or relok,"absolute_pass":absok,"relative_pass":relok,"governing":governing}
  assert o==d,(o,d)
  checks+=len(d);count+=1;n_pass+=d["within"];maxerr=max(maxerr,err)
 assert z["count"]==len(values) and z["passed"]==n_pass and z["failed"]==len(values)-n_pass and z["pass_fraction"]==str(F(n_pass,len(values))) and z["max_abs_error"]==str(maxerr);checks+=5
print(json.dumps({"cases":count,"field_checks":checks,"scope":"Abstract supplied pairs only; no inferred tolerances or consequential use."}))
