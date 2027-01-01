"""Independent modular representability oracle."""
from fractions import Fraction
from decimal import Decimal,localcontext
from random import Random
from decimal_representation import evaluate
import json
rng=Random(60)
tokens=["0","-0","1/3","1/549755813888","999999999999/999999999998","1/999999999999"]
tokens += [f"{rng.randrange(-10**11,10**11)}/{rng.randrange(1,10**12)}" for _ in range(800)]
tokens += [f"{rng.randrange(-10**7,10**7)}/{2**a*5**b}" for a in range(40) for b in range(18) if 2**a*5**b<10**12]
checks=0
for i in range(0,len(tokens),128):
 batch=tokens[i:i+128];places=rng.randrange(41)
 z=evaluate({"values":batch,"places":places})
 fits=terminating=0
 for j,(raw,row) in enumerate(zip(batch,z["records"])):
  x=Fraction(raw);n=x.denominator;scale=next((k for k in range(41) if pow(10,k,n)==0),None)
  with localcontext() as ctx:
   ctx.prec=110
   dec=format(Decimal(x.numerator)/Decimal(n),f".{scale}f") if scale is not None else None
  assert row["exact"]==str(x) and row["denominator"]==str(n)
  assert row["minimum_places"]==scale and row["decimal"]==dec
  assert row["terminates"]==(scale is not None)
  assert row["fits_places"]==(scale is not None and scale<=places)
  assert row["index"]==j and row["raw"]==raw
  assert (2**row["power_two"])*(5**row["power_five"])*int(row["residual_denominator"])==n
  assert int(row["residual_denominator"])%2 and int(row["residual_denominator"])%5
  fits+=row["fits_places"];terminating+=row["terminates"];checks+=10
 assert z["fits_count"]==fits and z["terminating_count"]==terminating and z["count"]==len(batch);checks+=3
print(json.dumps({"cases":len(tokens),"field_checks":checks,"scope":"exact rational input only; no inferred precision or physical use."}))
