"""Independent affine primitive, all 128 gap masks, signed area display control."""
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from pathlib import Path
import hashlib,json,itertools
pins={'curve.py':'3776966646359e6d92185182e18fc63fab16e939dede076e2287f6f5cac4f742','curve_gap.py':'f72482631c13660890c0d2c4254c02a907ffae59892631fa597df078cf626156','curve_round.py':'5c30df948ce590b4d25cf3c370b0dc288bc463ec5c4dac77ba414ffd5286454f'}
for p,h in pins.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from curve import analyze
from curve_gap import audit
from curve_round import reconcile
xs=[0,1,3,6,10,15,21]
nquery=0;gap_count=0;rounds=0;wrong_bridge=0;collapse=0;cases=[]
for slope,intercept in [(3,-7),(-2,21),(0,0),(1,10**16)]:
 ys=[slope*x+intercept for x in xs];queries=[str(x) for x in xs]+[str((xs[i]+xs[i+1])/2) for i in range(6)]
 a=dict(points=[dict(x=str(x),y=str(y)) for x,y in zip(xs,ys)],queries=queries)
 r=analyze(a)
 def antiderivative(x):return F(slope*x*x,2)+intercept*x
 area=antiderivative(xs[-1])-antiderivative(xs[0]);assert F(r['area_exact'])==area
 for q in r['queries']:assert F(q['value_exact'])==slope*F(q['query'])+intercept;nquery+=1
 for mode,dec_mode in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
  for places in (0,1,3):
   d=reconcile(dict(curve=a,places=places,mode=mode))
   with localcontext() as ctx:
    ctx.prec=80
    expected=(Decimal(area.numerator)/Decimal(area.denominator)).quantize(Decimal(1).scaleb(-places),rounding=dec_mode)
   assert Decimal(d['rounded_total'])==expected
   assert sum(Decimal(x['conserved_display']) for x in d['segments'])==expected;rounds+=1
 for mask in itertools.product((False,True),repeat=7):
  b=dict(points=[dict(x=str(x),y=str(y) if valid else None) for x,y,valid in zip(xs,ys,mask)],queries=queries)
  g=audit(b);seg=[i for i in range(6) if mask[i] and mask[i+1]]
  width=sum(xs[i+1]-xs[i] for i in seg)
  expected=sum((antiderivative(xs[i+1])-antiderivative(xs[i]) for i in seg),F(0))
  s=g['summary'];assert F(s['covered_width'])==width and F(s['coverage'])==F(width,21)
  assert s['known_area']==(str(expected) if seg else None)
  assert s['full_area']==(str(area) if width==21 else None)
  for i,q in enumerate(g['queries']):
   valid=mask[i] if i<7 else mask[i-7] and mask[i-6]
   assert q['value_exact']==(str(slope*F(q['query'])+intercept) if valid else None)
   nquery+=1
  # A naive span from first to last observed point falsely covers gaps.
  known=[x for x,v in zip(xs,mask) if v]
  if len(known)>1 and known[-1]-known[0]!=width:wrong_bridge+=1
  gap_count+=1
  cases.append(dict(slope=slope,intercept=intercept,mask=''.join(str(int(v)) for v in mask),covered_width=width,known_area=s['known_area']))
for offset in [10**16,10**18,10**20]:
 a=dict(points=[dict(x=str(offset),y='-1'),dict(x=str(offset+1),y='1')],queries=[str(offset)+'.5'])
 r=analyze(a);assert r['queries'][0]['value_exact']=='0' and r['queries'][0]['float_state']=='collapsed_x';collapse+=1
print(json.dumps(dict(pins=pins,gap_mask_cases=gap_count,query_checks=nquery,rounding_checks=rounds,naive_bridge_disconfirmed=wrong_bridge,collapsed_float_examples=collapse,mismatches=0,cases=cases),sort_keys=True,indent=2))
