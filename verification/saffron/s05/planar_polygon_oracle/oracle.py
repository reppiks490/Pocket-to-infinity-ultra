"""Independent rectangle subtraction, affine invariance, snap displacement and masks."""
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal,ROUND_HALF_EVEN,ROUND_HALF_UP
import hashlib,json,random,itertools
pins={'polygon.py':'bf03b935d3c7ed2f21c1b4f3c684bc38ad81497eef44caad34a150768a50acb0','polygon_snap.py':'54dbad31cd7499e7cb285bd84127ae87a4bd748c9a73732426e55e213ff1a2ef','polygon_coverage.py':'7f75fc5bfcdda58e8c5cf25936575d8971777b241046a7eb5ff92d241c639f3d'}
for p,h in pins.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from polygon import measure
from polygon_snap import snap
from polygon_coverage import audit
def req(pts):return dict(points=[dict(x=str(x),y=str(y)) for x,y in pts])
rng=random.Random(46105);cases=[];checks=0;collapsed=0
for i in range(120):
 w,h=rng.randint(2,20),rng.randint(2,20);u,v=rng.randint(1,w-1),rng.randint(1,h-1)
 # Rectangle minus upper right rectangle.
 pts=[(0,0),(w,0),(w,v),(u,v),(u,h),(0,h)]
 removed=(w-u)*(h-v);area=w*h-removed
 cx=(F(w*h*w,2)-F(removed*(u+w),2))/area;cy=(F(w*h*h,2)-F(removed*(v+h),2))/area
 k=rng.randint(1,10);dx=10**18 if i%3==0 else -i;dy=-10**18 if i%4==0 else i;flip=-1 if i%2 else 1
 transformed=[(dx+flip*k*x,dy+k*y) for x,y in pts]
 if i%5==0:transformed.reverse()
 r=measure(req(transformed));expected=area*k*k
 assert F(r['area_exact'])==expected and F(r['centroid']['x'])==dx+flip*k*cx and F(r['centroid']['y'])==dy+k*cy
 assert F(r['signed_area_exact'])==expected*flip*(-1 if i%5==0 else 1)
 if F(r['float_naive_error_exact']):collapsed+=1
 checks+=1;cases.append(dict(id=i,area=str(expected),centroid=r['centroid'],float_error=r['float_naive_error_exact']))
mask_checks=0
for mask in itertools.product((False,True),repeat=6):
 pts=[(0,0),(3,0),(3,1),(1,1),(1,3),(0,3)]
 p=[dict(x=str(x),y=str(y)) if b else dict(x=str(x)) for (x,y),b in zip(pts,mask)]
 r=audit(dict(points=p));count=sum(mask)
 assert F(r['coordinate_coverage'])==F(6+count,12) and F(r['vertex_coverage'])==F(count,6)
 assert (r['measurement'] is not None)==all(mask);mask_checks+=1
snap_checks=0
for j in range(100):
 # Decimal tenths avoid binary parsing; shape may collapse after snap.
 x,y=Decimal(rng.randrange(-10,10))/10,Decimal(rng.randrange(-10,10))/10
 w,h=Decimal(rng.randrange(1,30))/10,Decimal(rng.randrange(1,30))/10
 pts=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
 mode='half_even' if j%2 else 'half_up';dm=ROUND_HALF_EVEN if j%2 else ROUND_HALF_UP
 a=dict(polygon=req(pts),step='1',origin=dict(x='0',y='0'),mode=mode)
 # normalize Decimal lexical exponent for zeros.
 for p in a['polygon']['points']:
  for k in ('x','y'):p[k]=format(Decimal(p[k]),'f')
 r=snap(a);expected=[(int(u.quantize(Decimal(1),rounding=dm)),int(v.quantize(Decimal(1),rounding=dm))) for u,v in pts]
 assert [(int(p['x']),int(p['y'])) for p in r['snapped_points']]==expected
 max_shift=max((F(u)-a0)**2+(F(v)-b0)**2 for (u,v),(a0,b0) in zip(expected,[(F(x),F(y)) for x,y in pts]))
 assert F(r['max_squared_shift_exact'])==max_shift
 assert (r['status']=='valid')==(len(set(expected))==4)
 snap_checks+=1
assert collapsed>0
print(json.dumps(dict(pins=pins,transformed_composite_shapes=checks,float_error_cases=collapsed,coordinate_masks=mask_checks,snap_decimal_cases=snap_checks,mismatches=0,cases=cases),sort_keys=True,indent=2))
