"""Sparse abstract weighted mean range, observed scope only, no imputation."""
import json,re,sys
from weighted_range import parse,summarize
from weighted_display import presentation
def invalid_constant(x):raise ValueError('nonfinite JSON')
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'declared_ids','records','places','mode'}:raise ValueError('invalid schema')
 ids=o['declared_ids'];records=o['records']
 if not isinstance(ids,list) or not 1<=len(ids)<=64 or any(not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',i) for i in ids) or len(set(ids))!=len(ids):raise ValueError('invalid declared IDs')
 if not isinstance(records,list) or len(records)>len(ids):raise ValueError('invalid records')
 vals={}
 for x in records:
  if not isinstance(x,dict) or set(x)!={'id','value'} or not isinstance(x['id'],str) or x['id'] not in ids or x['id'] in vals:raise ValueError('invalid record identity')
  vals[x['id']]=x['value']
 counts=dict(absent=0,null=0,blank=0,invalid=0,observed=0);rows=[];known=[]
 for i in ids:
  v=vals.get(i);r=None
  if i not in vals:state='absent'
  elif v is None:state='null'
  elif isinstance(v,str) and not v.strip():state='blank'
  else:
   try:r=parse(v);state='observed';known.append(r)
   except ValueError:state='invalid'
  counts[state]+=1;rows.append(dict(id=i,present=i in vals,raw=v,state=state,parsed=dict(zip(('value_low','value_high','weight_low','weight_high'),map(str,r))) if r else None))
 obs=summarize(known) if known else None
 pres=presentation(obs['minimum'] if obs else None,obs['maximum'] if obs else None,o['places'],o['mode'])
 complete=len(known)==len(ids)
 return dict(records=rows,counts=counts,declared=len(ids),observed=len(known),unavailable=len(ids)-len(known),complete=complete,observed_range=obs,observed_display=pres,complete_range=obs if complete else None,complete_status='defined' if complete and obs['positive_total_possible'] else 'undefined' if complete else 'unknown',scope='observed independent abstract boxes only; no imputation or actual mean inference')
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw,parse_constant=invalid_constant)),sort_keys=True,allow_nan=False))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
