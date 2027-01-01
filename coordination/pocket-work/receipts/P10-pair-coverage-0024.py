"""Independent exact pair coverage reference on bounded ordinary synthetic values."""
from collections import Counter
from fractions import Fraction as F
from unit_coverage import inspect_pairs
def q(value,unit):return dict(value=value,unit=unit)
cases=[
 ({"before":q("32","degF"),"after":q("33","degF")},"valid","valid","exact_only",F("273.15"),F("273.15")+F(5,9),F(5,9)),
 ({"before":q("0","degC"),"after":q("273.15","K")},"valid","valid","decimal_eligible",F("273.15"),F("273.15"),F(0)),
 ({"before":q("0","K"),"after":q("1","K")},"valid","valid","decimal_eligible",F(0),F(1),F(1)),
 ({"before":q("273.15","K")},"valid","not_supplied","incomplete",F("273.15"),None,None),
 ({"before":None,"after":q("1","K")},"reported_null","valid","incomplete",None,F(1),None),
 ({"before":{"value":"1"},"after":q("0","K")},"missing_field","valid","incomplete",None,F(0),None),
 ({"before":q("1","dK"),"after":q("0","K")},"invalid","valid","invalid",None,F(0),None),
 ({"before":q("-1","K"),"after":None},"invalid","reported_null","invalid",None,None,None),
 ({}, "not_supplied","not_supplied","incomplete",None,None,None)]
def exact(v):return None if v is None else str(v)
fields=0
for n in (0,1,2,3,9,19,100,499,500):
 p=[dict(id=f"T{i:03}",**cases[i%len(cases)][0]) for i in range(n)]
 a=dict(dimension="temperature_absolute",pairs=list(reversed(p)));r=inspect_pairs(a)
 selected=[cases[i%len(cases)] for i in range(n)]
 s=r["summary"];assert len(r["rows"])==n
 for i,t in enumerate(r["rows"]):
  _,bs,cs,ps,b,c,d=selected[i]
  assert (t["id"],t["before_state"],t["after_state"],t["pair_state"],t["before_exact"],t["after_exact"],t["delta_exact"])==(f"T{i:03}",bs,cs,ps,exact(b),exact(c),exact(d))
  fields+=7
 d=[z[-1] for z in selected if z[-1] is not None];e=sum(z[3]=="decimal_eligible" for z in selected)
 assert (s["pairs"],s["comparable"],s["decimal_eligible"],s["comparable_fraction"],s["decimal_eligible_fraction"],s["delta_sum_exact"],s["mean_delta_exact"])==(n,len(d),e,str(F(len(d),n)) if n else None,str(F(e,n)) if n else None,str(sum(d,F(0))) if d else None,str(sum(d,F(0))/len(d)) if d else None)
 for key,i in [("before_states",1),("after_states",2),("pair_states",3)]:
  expect=Counter(z[i] for z in selected);assert all(v==expect[k] for k,v in s[key].items())
  fields+=len(s[key])
 fields+=7
 assert inspect_pairs(dict(a,pairs=p))==r
ref=0
for bad in [dict(dimension="length",pairs=[{"id":"x"},{"id":"x"}]),dict(dimension="length",pairs=[{"id":"bad id"}]),dict(dimension="length",pairs=[{"id":"x","extra":1}]),dict(dimension="length",pairs=[{"id":f"x{i}"} for i in range(501)]),dict(dimension=[],pairs=[])]:
 try:inspect_pairs(bad)
 except ValueError:ref+=1
 else:raise AssertionError(bad)
print(dict(cases=9,field_checks=fields,refusals=ref,max_pairs=500))
