"""Explicit exact paired ordinary-unit comparison, no inference or rounded substitution."""
import re,json,sys,math
from fractions import Fraction as F
ZERO=F(0);ONE=F(1)
TABLE={
 "length":("m",{"m":(ONE,ZERO),"cm":(F(1,100),ZERO),"mm":(F(1,1000),ZERO),"in":(F(127,5000),ZERO),"ft":(F(381,1250),ZERO)}),
 "mass":("kg",{"kg":(ONE,ZERO),"g":(F(1,1000),ZERO)}),
 "duration":("s",{"s":(ONE,ZERO),"min":(F(60),ZERO),"h":(F(3600),ZERO)}),
 "temperature_absolute":("K",{"K":(ONE,ZERO),"degC":(ONE,F(5463,20)),"degF":(F(5,9),F(45967,180))}),
 "temperature_difference":("dK",{"dK":(ONE,ZERO),"dC":(ONE,ZERO),"dF":(F(5,9),ZERO)})}
def exact_decimal(x):
    d=x.denominator;k2=k5=0
    while d%2==0:d//=2;k2+=1
    while d%5==0:d//=5;k5+=1
    if d!=1:return None
    k=max(k2,k5);n=abs(x.numerator)*2**(k-k2)*5**(k-k5)
    s=str(n).zfill(k+1)
    return ("-" if x<0 else "")+(s[:-k]+"."+s[-k:] if k else s)
def bridge(s,x):
    return s is not None and abs(x)<=10**9 and len(s)<=48 and F(str(float(s)))==x
def convert(d,x):
    if type(d) is not str or d not in TABLE or type(x) is not dict or x.keys()!={"value","unit"}:raise ValueError("explicit dimension and quantity required")
    v,u=x["value"],x["unit"]
    if type(v) is not str or len(v)>48 or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?",v):raise ValueError("bounded plain decimal string required")
    if type(u) is not str or u not in TABLE[d][1]:raise ValueError("unknown or incompatible unit")
    factor,offset=TABLE[d][1][u];z=F(v)*factor+offset
    if d=="temperature_absolute" and z<0:raise ValueError("absolute temperature below zero kelvin")
    return z
def compare(a):
    if type(a) is not dict or a.keys()!={"dimension","before","after"}:raise ValueError("explicit dimension, before and after required")
    d=a["dimension"];b=convert(d,a["before"]);c=convert(d,a["after"])
    bs,cs=exact_decimal(b),exact_decimal(c)
    return {"dimension":d,"base_unit":TABLE[d][0],"delta_unit":"dK" if d=="temperature_absolute" else TABLE[d][0],"before_exact":str(b),"after_exact":str(c),"delta_exact":str(c-b),"before_decimal":bs,"after_decimal":cs,"decimal_pair_eligible":bridge(bs,b) and bridge(cs,c),"scope":"Exact rational conversion; decimal eligibility is display roundtrip only, never automatic rounding or native import."}
if __name__=="__main__":print(json.dumps(compare(json.load(sys.stdin)),sort_keys=True,indent=2))
