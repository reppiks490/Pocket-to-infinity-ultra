"""Exact possible abstract integer counts for a rounded percentage label."""
from fractions import Fraction as F
from preimage import interval
import json,sys
def bounds(n,row):
 if type(n) is not int or not 1<=n<=10**9:raise ValueError('denominator must be 1..10^9')
 if not isinstance(row,dict) or set(row)!={'display','places','mode'} or type(row['places']) is not int or not 0<=row['places']<=6:raise ValueError('invalid percentage label')
 r=interval(row['display'],row['places'],row['mode'])
 if not 0<=F(r['display'])<=100:raise ValueError('percent must lie in 0..100')
 a,b=F(r['lower'])*n/100,F(r['upper'])*n/100
 lo=-((-a.numerator)//a.denominator);hi=b.numerator//b.denominator
 if F(lo)==a and not r['lower_closed']:lo+=1
 if F(hi)==b and not r['upper_closed']:hi-=1
 lo=max(0,lo);hi=min(n,hi)
 return dict(label=r,minimum=lo if lo<=hi else None,maximum=hi if lo<=hi else None,possible_count_values=max(0,hi-lo+1),compatible=lo<=hi)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'denominator','label'}:raise ValueError('invalid schema')
 return dict(denominator=o['denominator'],**bounds(o['denominator'],o['label']),scope='abstract categorical integer counts only; no actual count recovery or individual inference')
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
