import json,sys,hashlib
from pathlib import Path
from fractions import Fraction as F
from measure_ops import tolerance
cases=[]
def result(a):
 try:
  r=tolerance(a)
  return dict(counts=r['counts'],items=[dict(status=x['status'],nominal=str(F(int(x['nominal']['numerator']),int(x['nominal']['denominator']))),lower=str(F(int(x['interval_lower']['numerator']),int(x['interval_lower']['denominator']))),upper=str(F(int(x['interval_upper']['numerator']),int(x['interval_upper']['denominator']))),display=x['nominal']['display']) for x in r['items']])
 except ValueError:return 'refused'
def check(id,args,want):
 x=result(args);cases.append(dict(id=id,args=args,expected=want,actual=x,pass_=x==want))
rows=[dict(value=v,half_width=w,unit='F') for v,w in [('41','9'),('50','1.8'),('53.6','1.8'),('32','0'),('31.999999999999','0')]]
vals=[('within',F(5),F(0),F(10)),('overlaps_boundary',F(10),F(9),F(11)),('outside',F(12),F(11),F(13)),('within',F(0),F(0),F(0)),('outside',F(-1,1800000000000),F(-1,1800000000000),F(-1,1800000000000))]
for unit,lo,hi,offset,displays in [('C','0','10',F(0),['5.00','10.00','12.00','0.00','0.00']),('K','273.15','283.15',F('273.15'),['278.15','283.15','285.15','273.15','273.15'])]:
 expected=dict(counts=dict(within=2,outside=2,overlaps_boundary=1),items=[dict(status=status,nominal=str(v+offset),lower=str(l+offset),upper=str(h+offset),display=d) for (status,v,l,h),d in zip(vals,displays)])
 check(f'unit-invariance-{unit}',dict(items=rows,to_unit=unit,lower=lo,upper=hi,places=2),expected)
for id,w,want in [('exact-absolute-zero','0',dict(counts=dict(within=1,outside=0,overlaps_boundary=0),items=[dict(status='within',nominal='0',lower='0',upper='0',display='0.00')])),('interval-below-absolute-zero','0.01','refused')]:
 check(id,dict(items=[dict(value='-459.67',half_width=w,unit='F')],to_unit='K',lower='0',upper='1',places=2),want)
assert cases[0]['actual']['items'][3]['display']==cases[0]['actual']['items'][4]['display'] and cases[0]['actual']['items'][3]['status']!=cases[0]['actual']['items'][4]['status'] # rounded-first classification gives wrong status
print(json.dumps(dict(target_commit='b5a2ec877391b710e84a3487b6f91e3673b2d107',target_sha256=hashlib.sha256(Path('measure_ops.py').read_bytes()).hexdigest(),python=sys.version,scope='synthetic descriptive interval math only, no calibration, compliance or safety decision',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
