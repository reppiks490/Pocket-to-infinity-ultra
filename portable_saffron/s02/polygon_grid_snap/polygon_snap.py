"""Exact grid snap diagnostic, never edits supplied ring."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
if hashlib.sha256(Path(__file__).with_name('polygon.py').read_bytes()).hexdigest()!='bf03b935d3c7ed2f21c1b4f3c684bc38ad81497eef44caad34a150768a50acb0':raise ValueError('polygon pin mismatch')
from polygon import measure,num,need,unique
def rounded(x,mode):
 sign=-1 if x<0 else 1;x=abs(x);n,r=divmod(x.numerator,x.denominator)
 return sign*(n+(2*r>x.denominator or (2*r==x.denominator and (mode=='half_up' or n%2))))
def dec(x):
 # Input decimals have <=18 fractional digits. Integer multiples retain this property.
 s=x*10**18;assert s.denominator==1;n=s.numerator;v=str(abs(n)).zfill(19)
 return ('-' if n<0 else '')+(v[:-18]+'.'+v[-18:]).rstrip('0').rstrip('.')
def snap(a):
 need(type(a) is dict and set(a)=={'polygon','step','origin','mode'},'schema')
 step=num(a['step']);need(step>0,'positive grid step');o=a['origin'];need(type(o) is dict and set(o)=={'x','y'},'origin schema')
 x0,y0=num(o['x']),num(o['y']);mode=a['mode'];need(mode in ('half_even','half_up'),'rounding mode')
 original=measure(a['polygon']);pts=[];shifts=[]
 for p in a['polygon']['points']:
  x,y=num(p['x']),num(p['y']);u=x0+rounded((x-x0)/step,mode)*step;v=y0+rounded((y-y0)/step,mode)*step
  pts.append(dict(x=dec(u),y=dec(v)));shifts.append((u-x)**2+(v-y)**2)
 try:result=measure(dict(points=pts));status='valid';reason=None
 except ValueError as exc:result=None;status='invalid_snapped';reason=str(exc)
 return dict(status=status,reason=reason,step=a['step'],mode=mode,origin=o,original_measurement=original,snapped_points=pts,snapped_measurement=result,area_change_exact=None if result is None else str(F(result['area_exact'])-F(original['area_exact'])),orientation_changed=None if result is None else result['orientation']!=original['orientation'],max_squared_shift_exact=str(max(shifts)),scope='Diagnostic only: snapped invalid shapes are not silently repaired, original unchanged; half_up ties away from grid origin.')
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound');print(json.dumps(snap(json.loads(s,object_pairs_hook=unique)),sort_keys=True,indent=2,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
