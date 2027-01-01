"""Sparse forward differences; no imputation or bridging unavailable positions."""
from fractions import Fraction as F
import json,re,sys
from differences import literal
from rounding import fixed
STATES=('absent','null','blank','invalid','observed')
def source(row):
 if 'value' not in row:return 'absent',None,None
 v=row['value'];raw=json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
 if v is None:return 'null',raw,None
 if isinstance(v,str) and not v.strip():return 'blank',raw,None
 try:return 'observed',raw,literal(v)
 except ValueError:return 'invalid',raw,None
def step(row):
 return [b-a if a is not None and b is not None else None for a,b in zip(row,row[1:])]
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'items','order','places','mode'}:raise ValueError('invalid schema')
 k=o['order'];p=o['places'];mode=o['mode'];items=o['items']
 if not isinstance(items,list) or not 2<=len(items)<=64 or type(k) is not int or not 1<=k<=min(8,len(items)-1) or type(p) is not int or not 0<=p<=32 or mode not in ('half_even','half_up'):raise ValueError('invalid count/order/precision/mode')
 records=[];x=[];ids=set();states={s:0 for s in STATES}
 for item in items:
  if not isinstance(item,dict) or not {'id'}<=set(item)<={'id','value'}:raise ValueError('invalid item schema')
  ident=item['id']
  if not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}',ident) or ident in ids:raise ValueError('invalid/duplicate id')
  ids.add(ident);state,raw,v=source(item);states[state]+=1;x.append(v);records.append(dict(id=ident,state=state,raw_json=raw,value=str(v) if v is not None else None))
 a=[F(fixed(v,p,mode)) if v is not None else None for v in x];levels=[]
 for j in range(k+1):
  bound=F(2**j,2*10**p);cells=[];known=0;different=0
  for i,(v,w) in enumerate(zip(x,a)):
   late=early=err=changed=None
   if v is not None:
    known+=1;late=fixed(v,p,mode);early=str(w);err=str(w-v);assert abs(w-v)<=bound;changed=w!=F(late);different+=changed
   cells.append(dict(start=i,end=i+j,start_id=records[i]['id'],end_id=records[i+j]['id'],exact=str(v) if v is not None else None,rounded_exact=late,rounded_inputs_first=early,early_minus_exact=err,different_display=changed))
  levels.append(dict(order=j,declared=len(x),known=known,unavailable=len(x)-known,early_error_bound=str(bound),different_display_count=different,cells=cells))
  x=step(x);a=step(a)
 return dict(declared=len(items),observed=states['observed'],states=states,max_order=k,places=p,mode=mode,total_cells=sum(z['declared'] for z in levels),known_cells=sum(z['known'] for z in levels),records=records,levels=levels)
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
