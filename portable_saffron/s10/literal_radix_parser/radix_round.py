"""Exact fixed-place rounding of abstract rational numbers in radix 2..36."""
import json,re,sys
from fractions import Fraction as F
DIGITS='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
R=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:/[1-9][0-9]{0,23})?\Z')
def need(c,m):
 if not c:raise ValueError(m)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def rational(v):need(type(v)is str and R.fullmatch(v),'bounded rational string');return F(v)
def radix_int(n,b):
 if n==0:return '0'
 a=[]
 while n:n,r=divmod(n,b);a.append(DIGITS[r])
 return ''.join(reversed(a))
def round_value(d):
 need(type(d)is dict and set(d)=={'value','base','places','mode'},'schema');v=rational(d['value']);b=d['base'];p=d['places'];m=d['mode'];need(type(b)is int and 2<=b<=36 and type(p)is int and 0<=p<=32 and m in ('half_even','half_away'),'base/precision/mode')
 scale=b**p;z=abs(v)*scale;q,r=divmod(z.numerator,z.denominator);inc=2*r>z.denominator or (2*r==z.denominator and (m=='half_away' or q%2==1));n=(q+int(inc))*(-1 if v<0 else 1)
 t=radix_int(abs(n),b).rjust(p+1,'0');t=t[:-p]+'.'+t[-p:]if p else t;t=('-' if n<0 else '')+t
 out=F(n,scale);return dict(raw=d['value'],exact=str(v),base=b,places=p,mode=m,text=t,scaled_integer=str(n),rounded=str(out),error=str(out-v),tie=2*r==z.denominator,scope='Abstract numeric radix formatting only; half-even means parity of exact scaled integer, even in odd bases; negative rounded zero normalized.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(round_value(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
