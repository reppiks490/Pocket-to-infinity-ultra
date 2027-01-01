"""Observed abstract categorical percentage label coverage, without imputation."""
import json,re,sys
from count_label import bounds
from count_partition import evaluate as partition
def invalid_constant(x):raise ValueError('nonfinite JSON')
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'denominator','declared_ids','records'}:raise ValueError('invalid schema')
 n=o['denominator'];ids=o['declared_ids'];records=o['records']
 if type(n) is not int or not 1<=n<=10**9 or not isinstance(ids,list) or not 1<=len(ids)<=64 or any(not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',i) for i in ids) or len(set(ids))!=len(ids):raise ValueError('invalid denominator or IDs')
 if not isinstance(records,list) or len(records)>len(ids):raise ValueError('invalid records')
 values={}
 for r in records:
  if not isinstance(r,dict) or set(r)!={'id','value'} or not isinstance(r['id'],str) or r['id'] not in ids or r['id'] in values:raise ValueError('invalid record identity')
  values[r['id']]=r['value']
 out=[];known=[];counts=dict(absent=0,null=0,blank=0,invalid=0,observed=0)
 for i in ids:
  v=values.get(i);parsed=None
  if i not in values:state='absent'
  elif v is None:state='null'
  elif isinstance(v,str) and not v.strip():state='blank'
  else:
   try:parsed=bounds(n,v);state='observed';known.append(parsed)
   except ValueError:state='invalid'
  counts[state]+=1;out.append(dict(id=i,present=i in values,raw=v,state=state,range=parsed))
 valid=bool(known) and all(r['compatible'] for r in known)
 observed_lo=sum(r['minimum'] for r in known) if valid else None
 observed_hi=sum(r['maximum'] for r in known) if valid else None
 complete=len(known)==len(ids)
 report=partition(dict(denominator=n,categories=[dict(id=i,label=values[i]) for i in ids])) if complete else None
 return dict(denominator=n,records=out,counts=counts,declared=len(ids),observed=len(known),unavailable=len(ids)-len(known),impossible_labels=sum(not r['compatible'] for r in known),complete=complete,observed_minimum_sum=observed_lo,observed_maximum_sum=observed_hi,complete_compatible=report['compatible'] if report else None,complete_partition=report,scope='observed abstract categories only; no inferred missing or actual counts')
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw,parse_constant=invalid_constant)),sort_keys=True,allow_nan=False))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
