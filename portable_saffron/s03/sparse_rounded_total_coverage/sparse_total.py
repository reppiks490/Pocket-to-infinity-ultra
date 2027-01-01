"""Coverage and compatibility for independent abstract rounded labels, without imputation."""
import json,re,sys
def invalid_constant(value):raise ValueError('non-finite JSON literal')
from rounded_total import label,parts,intersect
from interval_sum import sum_bounds
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'declared_ids','records','total'}:raise ValueError('invalid schema')
 ids=o['declared_ids'];records=o['records'];total=label(o['total'])
 if not isinstance(ids,list) or not 1<=len(ids)<=64 or any(not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',i) for i in ids) or len(set(ids))!=len(ids):raise ValueError('invalid declared IDs')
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
   try:parsed=label(v);state='observed';known.append(parts(parsed))
   except ValueError:state='invalid'
  counts[state]+=1
  out.append(dict(id=i,present=i in values,raw=v,state=state,label=parsed))
 observed=sum_bounds(known) if known else None
 complete=len(known)==len(ids)
 shared=intersect(parts(observed),parts(total)) if complete else None
 return dict(records=out,counts=counts,declared=len(ids),observed=len(known),unavailable=len(ids)-len(known),complete=complete,observed_total=observed,reported_total=total,complete_intersection=shared,complete_compatible=(shared is not None) if complete else None,scope='observed independent abstract labels only; no imputation or inferred actual values')
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw,parse_constant=invalid_constant)),sort_keys=True,allow_nan=False))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
