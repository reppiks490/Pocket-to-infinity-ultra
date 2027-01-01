"""Exact rational set compatible with a canonical rounded decimal display."""
from fractions import Fraction as F
import re,json,sys
def interval(display,places,mode):
 if type(places) is not int or not 0<=places<=32 or mode not in ('half_even','half_up') or not isinstance(display,str) or len(display)>128:raise ValueError('invalid precision/mode/display')
 suffix='' if not places else r'\.[0-9]{'+str(places)+'}'
 if not re.fullmatch(r'-?(?:0|[1-9][0-9]*)'+suffix,display):raise ValueError('noncanonical fixed decimal')
 n=int(display.replace('.',''))
 if n==0 and display.startswith('-'):raise ValueError('negative zero not canonical')
 q=10**places;lo=F(2*n-1,2*q);hi=F(2*n+1,2*q)
 if mode=='half_even':lc=hc=(n%2==0)
 else:lc=n>0;hc=n<0
 return dict(display=display,places=places,mode=mode,lower=str(lo),upper=str(hi),lower_closed=lc,upper_closed=hc,quantum=str(F(1,q)))
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'display','places','mode'}:raise ValueError('invalid schema')
 return interval(o['display'],o['places'],o['mode'])
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(4097)
  if len(b)>4096:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
