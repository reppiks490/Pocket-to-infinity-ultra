"""Independent max-size typed abstract concentration CSV grid."""
import csv,io,json,hashlib
from fractions import Fraction as F
from decimal import Decimal,ROUND_HALF_UP,localcontext
from concentration_csv import export
FIELDS='kind id state raw_json value rank population_share cumulative_share population_share_display population_share_error cumulative_share_display cumulative_share_error detail'.split()
def main():
 items=[dict(id='r'+str(i),value='0' if i<63 else '1') for i in range(64)]
 data=export(dict(items=items,places=3,mode='half_up'))
 actual=list(csv.reader(io.StringIO(data,newline=''),strict=True));assert actual.pop(0)==FIELDS;actual=[[json.loads(z) for z in r] for r in actual]
 exp=[]
 def add(**kw):exp.append([kw.get(k) for k in FIELDS])
 for k,v in [('declared',64),('observed',64),('unavailable',0),('complete',True),('observed_status','defined'),('complete_status','defined'),('scope','observed_values_only'),('places',3),('mode','half_up'),('state_absent',0),('state_null',0),('state_blank',0),('state_invalid',0),('state_observed',64),('observed_count',64),('observed_total','1'),('observed_mean','1/64'),('observed_gini','63/64'),('observed_max_gini','63/64'),('quantum','1/1000'),('error_bound','1/2000'),('gini_display','0.984'),('gini_error','-3/8000')]:add(kind='summary',id=k,detail=v)
 for i in items:add(kind='record',state='observed',id=i['id'],value=i['value'],raw_json=json.dumps(i['value']))
 for i in range(1,65):
  p=F(i,64);c=F(i==64)
  with localcontext() as ctx:
   ctx.prec=64;pd=str((Decimal(i)/Decimal(64)).quantize(Decimal('0.001'),rounding=ROUND_HALF_UP))
  cd='1.000' if i==64 else '0.000'
  add(kind='rank',rank=i,value=str(c),population_share=str(p),cumulative_share=str(c),population_share_display=pd,population_share_error=str(F(pd)-p),cumulative_share_display=cd,cumulative_share_error='0')
 assert len(actual)==len(exp)==151
 assert all(type(a) is type(b) and a==b for r,s in zip(actual,exp) for a,b in zip(r,s))
 for i,j,v in [(23,4,None),(87,6,'0'),(14,12,63)]:
  mutated=[r[:] for r in actual];mutated[i][j]=v;assert mutated!=exp
 print(json.dumps(dict(rows=151,columns=13,positions=1963,mismatches=0,mutations_rejected=3,csv_sha256=hashlib.sha256(data.encode()).hexdigest(),scope='actual isolated, no spreadsheet application'),sort_keys=True))
if __name__=='__main__':main()
