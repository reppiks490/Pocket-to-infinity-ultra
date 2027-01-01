"""Compare rounding inputs first versus rounding exact forward differences."""
from fractions import Fraction as F
import json,sys
from differences import evaluate as diff,table
def fixed(v,p,mode):
 n=abs(v)*10**p;q,r=divmod(n.numerator,n.denominator)
 if 2*r>n.denominator or (2*r==n.denominator and (mode=='half_up' or q%2)):q+=1
 if v<0:q=-q
 s=str(abs(q)).zfill(p+1)
 return ('-' if q<0 else '')+(s if not p else s[:-p]+'.'+s[-p:])
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'values','order','places','mode'}:raise ValueError('invalid schema')
 p=o['places'];mode=o['mode']
 if type(p) is not int or not 0<=p<=32 or mode not in ('half_even','half_up'):raise ValueError('invalid precision or mode')
 d=diff({k:o[k] for k in ('values','order')});v=list(map(F,d['levels'][0]['values']));early=table([F(fixed(x,p,mode)) for x in v],o['order']);levels=[]
 for row,a in zip(d['levels'],early):
  j=row['order'];x=list(map(F,row['values']));late=[fixed(y,p,mode) for y in x];before=list(map(str,a));err=[u-w for u,w in zip(a,x)];bound=F(2**j,2*10**p)
  assert all(abs(e)<=bound for e in err)
  levels.append(dict(order=j,exact=row['values'],rounded_exact=late,rounded_inputs_first=before,early_minus_exact=list(map(str,err)),early_error_bound=str(bound),different_display_count=sum(u!=F(w) for u,w in zip(a,late))))
 return dict(places=p,mode=mode,declared=d['declared'],max_order=d['max_order'],levels=levels)
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
