"""Check exact aggregate-count feasibility for disjoint abstract categories."""
import json,re,sys
from count_label import bounds
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'denominator','categories'}:raise ValueError('invalid schema')
 n=o['denominator'];xs=o['categories']
 if type(n) is not int or not 1<=n<=10**9 or not isinstance(xs,list) or not 1<=len(xs)<=64:raise ValueError('invalid size')
 seen=set();rows=[]
 for x in xs:
  if not isinstance(x,dict) or set(x)!={'id','label'} or not isinstance(x['id'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',x['id']) or x['id'] in seen:raise ValueError('invalid category')
  seen.add(x['id']);rows.append(dict(id=x['id'],**bounds(n,x['label'])))
 possible=all(r['compatible'] for r in rows)
 lo=sum(r['minimum'] for r in rows) if possible else None
 hi=sum(r['maximum'] for r in rows) if possible else None
 ok=possible and lo<=n<=hi
 for r in rows:
  r['partition_minimum']=max(r['minimum'],n-(hi-r['maximum'])) if ok else None
  r['partition_maximum']=min(r['maximum'],n-(lo-r['minimum'])) if ok else None
 return dict(denominator=n,categories=rows,declared=len(rows),independent_minimum_sum=lo,independent_maximum_sum=hi,compatible=ok,scope='exhaustive disjoint abstract categories only; no actual counts inferred')
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
