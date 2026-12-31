"""Independent exact rational comparable vs decimal-eligible denominator checks."""
import hashlib,json
from pathlib import Path
from fractions import Fraction as F
PIN="dd9a14e7188488ed21c6034a0943d8782f8ec028bdc2ff384474daeddc8dfe93"
assert hashlib.sha256(Path(__file__).with_name("unit_coverage.py").read_bytes()).hexdigest()==PIN
from unit_coverage import inspect_pairs
def q(v,u):return dict(value=v,unit=u)
templates=[(dict(before=q("32","degF"),after=q("33","degF")),F(5,9),False),(dict(before=q("0","degC"),after=q("273.15","K")),F(0),True),(dict(before=q("33","degF"),after=q("32","degF")),F(-5,9),False),(dict(before=q("0","degC")),None,False),(dict(before=q("1","dF"),after=q("1","K")),None,False)]
out=[]
for name,indices in [("empty",[]),("all_incomplete",[3,4]),("zero",[1]),("mixed",[0,1,3,4]),("maximum",list(range(5))*100)]:
 rows=[dict(id=f"R{i:03}",**templates[k][0]) for i,k in enumerate(indices)]
 ds=[templates[k][1] for k in indices if templates[k][1] is not None];eligible=sum(templates[k][2] for k in indices);total=sum(ds) if ds else None
 exp=dict(pairs=len(rows),comparable=len(ds),decimal_eligible=eligible,comparable_fraction=str(F(len(ds),len(rows))) if rows else None,decimal_eligible_fraction=str(F(eligible,len(rows))) if rows else None,delta_sum_exact=str(total) if ds else None,mean_delta_exact=str(total/len(ds)) if ds else None)
 r=inspect_pairs(dict(dimension="temperature_absolute",pairs=rows))["summary"];assert all(r[k]==v for k,v in exp.items())
 wrong=str(total/len(rows)) if ds else None
 out.append(dict(case=name,expected=exp,wrong_full_pair_mean=wrong,alternative_disconfirmed=wrong!=exp["mean_delta_exact"]))
assert out[3]["alternative_disconfirmed"] and out[4]["expected"]["delta_sum_exact"]=="0"
print(json.dumps(dict(source_sha256=PIN,cases=out,grade="actual isolated exact ordinary rational data; no inference or rounded substitution"),indent=2,sort_keys=True))
