"""Independent exact reference for ordinary paired unit conversion."""
from fractions import Fraction as F
from decimal import Decimal,localcontext
import itertools
from pair_units import compare
units={"length":{"m":"1","cm":".01","mm":".001","in":".0254","ft":".3048"},"mass":{"kg":"1","g":".001"},"duration":{"s":"1","min":"60","h":"3600"},"temperature_absolute":{"K":None,"degC":None,"degF":None},"temperature_difference":{"dK":None,"dC":None,"dF":None}}
def reference(d,s,u):
 x=F(s)
 if d=="temperature_absolute":return x if u=="K" else x+F("273.15") if u=="degC" else (x+F("459.67"))*5/9
 if d=="temperature_difference":return x*5/9 if u=="dF" else x
 return x*F(units[d][u])
def arg(d,b,u,c,v):return dict(dimension=d,before=dict(value=b,unit=u),after=dict(value=c,unit=v))
checks=fields=refusals=0
for dim,us in units.items():
 for u,v in itertools.product(us,repeat=2):
  cases=[("0","1"),("1.25","89.001"),("1000000000","0"),("1.0000000000000001","0"),("0.000000000000000000001","100000000000000000000000001")]
  if dim!="temperature_absolute":cases+=[("-4.999","-0.0001"),("-0","0")]
  for b,c in cases:
   r=compare(arg(dim,b,u,c,v));x,y=reference(dim,b,u),reference(dim,c,v)
   assert (F(r["before_exact"]),F(r["after_exact"]),F(r["delta_exact"]))==(x,y,y-x)
   for key,val in [("before_decimal",x),("after_decimal",y)]:
    with localcontext() as ctx:
     ctx.prec=200;dec=Decimal(val.numerator)/Decimal(val.denominator);finite=F(dec)==val
    assert (r[key] is not None)==finite
    if finite:assert F(r[key])==val
   expected=all(s is not None and len(s)<=48 and abs(z)<=10**9 and F(str(float(s)))==z for s,z in [(r["before_decimal"],x),(r["after_decimal"],y)])
   assert r["decimal_pair_eligible"] is expected
   rev=compare(arg(dim,c,v,b,u));assert F(rev["delta_exact"])==x-y
   checks+=1;fields+=7
for a in [arg("temperature_absolute","-273.15001","degC","0","K"),arg("temperature_absolute","-459.67001","degF","0","K"),arg("length","0","m","1","s"),arg("mass","1e-4","kg","0","kg"),arg("duration","1"*49,"s","0","s"),arg("temperature_difference","1","K","1","dK"),dict(arg("length","1","m","1","m"),extra=1)]:
 try:compare(a)
 except ValueError:refusals+=1
 else:raise AssertionError(a)
for a in [arg("temperature_absolute","-273.15","degC","0","K"),arg("temperature_absolute","-459.67","degF","0","K")]:
 assert F(compare(a)["delta_exact"])==0;checks+=1;fields+=1
print(dict(cases=checks,fields=fields,refusals=refusals,source_tests=3))
