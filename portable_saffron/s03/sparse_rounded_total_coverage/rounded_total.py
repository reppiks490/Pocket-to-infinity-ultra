"""Compatibility of an abstract table total with independently rounded labels."""
from fractions import Fraction as F
from preimage import interval
from interval_sum import sum_bounds
import json,sys
def label(row):
 if not isinstance(row,dict) or set(row)!={'display','places','mode'}:raise ValueError('invalid label')
 return interval(row['display'],row['places'],row['mode'])
def parts(row):return F(row['lower']),F(row['upper']),row['lower_closed'],row['upper_closed']
def intersect(a,b):
 lo,hi=max(a[0],b[0]),min(a[1],b[1])
 lc=all(x[2] for x in (a,b) if x[0]==lo)
 hc=all(x[3] for x in (a,b) if x[1]==hi)
 if lo>hi or lo==hi and not(lc and hc):return None
 return dict(lower=str(lo),upper=str(hi),lower_closed=lc,upper_closed=hc)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'labels','total'} or not isinstance(o['labels'],list) or not 1<=len(o['labels'])<=64:raise ValueError('expected 1..64 labels')
 rows=[label(x) for x in o['labels']];total=label(o['total'])
 summed=sum_bounds([parts(x) for x in rows])
 shared=intersect(parts(summed),parts(total))
 return dict(labels=rows,count=len(rows),attainable_total=summed,reported_total=total,intersection=shared,compatible=shared is not None,scope='independent abstract rounded labels; compatibility only, not actual values')
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
