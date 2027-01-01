"""Exact display-rounding audit for abstract vector decomposition."""
from fractions import Fraction as F
import json,sys
from projection import evaluate as project,dot
def fixed(v,p,mode):
 n=abs(v)*10**p;q,r=divmod(n.numerator,n.denominator)
 if 2*r>n.denominator or (2*r==n.denominator and (mode=='half_up' or q%2)):q+=1
 if v<0:q=-q
 s=str(abs(q)).zfill(p+1)
 return ('-' if q<0 else '')+(s if not p else s[:-p]+'.'+s[-p:])
def present(r,p,mode):
 if type(p) is not int or not 0<=p<=32 or mode not in ('half_even','half_up'):raise ValueError('invalid precision/mode')
 q=F(1,10**p);v=list(map(F,r['vector']));a=list(map(F,r['axis']));out=[]
 for i,x in enumerate(v):
  d=fixed(x,p,mode);row=dict(vector_display=d,axis_display=fixed(a[i],p,mode),projection_display=None,residual_display=None,reconstruction_minus_exact=None,reconstruction_minus_display=None)
  if r['projection'] is not None:
   u=fixed(F(r['projection'][i]),p,mode);w=fixed(F(r['residual'][i]),p,mode);total=F(u)+F(w);err=total-x
   assert abs(err)<=q
   row.update(projection_display=u,residual_display=w,reconstruction_minus_exact=str(err),reconstruction_minus_display=str(total-F(d)))
  out.append(row)
 drift=bound=None
 if r['projection'] is not None:
  drift=dot([F(x['residual_display']) for x in out],a);bound=q*sum(map(abs,a))/2;assert abs(drift)<=bound
 return dict(places=p,mode=mode,quantum=str(q),reconstruction_error_bound=str(q),rounded_residual_dot_exact_axis=str(drift) if drift is not None else None,rounded_residual_dot_bound=str(bound) if bound is not None else None,rows=out)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'vector','axis','places','mode'}:raise ValueError('invalid schema')
 r=project({k:o[k] for k in ('vector','axis')});r['presentation']=present(r,o['places'],o['mode']);return r
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
