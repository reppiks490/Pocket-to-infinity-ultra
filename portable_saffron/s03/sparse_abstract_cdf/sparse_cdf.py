"""Observed paired support CDF comparison; no imputation."""
import json,re,sys
from fractions import Fraction as F
from cdf_distance import literal,measure
from cdf_display import present
STATES=('absent','null','blank','invalid','observed')
def state(row,k):
 if k not in row:return 'absent',None,None
 x=row[k];raw=json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
 if x is None:return 'null',raw,None
 if isinstance(x,str) and not x.strip():return 'blank',raw,None
 try:
  v=literal(x)
  if v<0:raise ValueError('negative weight')
  return 'observed',raw,str(v)
 except ValueError:return 'invalid',raw,None
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'items','places','mode'} or not isinstance(o['items'],list) or not 1<=len(o['items'])<=64:raise ValueError('invalid schema/count')
 p,m=o['places'],o['mode']
 if type(p) is not int or not 0<=p<=32 or m not in ('half_even','half_up'):raise ValueError('invalid precision/mode')
 ids=set();points=set();records=[];pairs=[];states={k:{s:0 for s in STATES} for k in ('a','b')}
 for x in o['items']:
  if not isinstance(x,dict) or not {'id','point'}<=set(x)<={'id','point','a','b'}:raise ValueError('invalid item')
  i=x['id'];pt=literal(x['point'])
  if not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}',i) or i in ids or pt in points:raise ValueError('invalid/duplicate id or point')
  ids.add(i);points.add(pt);r=dict(id=i,point=str(pt),point_raw_json=json.dumps(x['point'],ensure_ascii=True))
  for k in ('a','b'):
   s,raw,v=state(x,k);states[k][s]+=1;r.update({k+'_state':s,k+'_raw_json':raw,k:v})
  r['paired']=r['a'] is not None and r['b'] is not None
  if r['paired']:pairs.append((pt,F(r['a']),F(r['b'])))
  records.append(r)
 d=measure(pairs) if pairs else None;pr=present(d,p,m) if d else None
 complete=len(pairs)==len(records);status=d['status'] if d else 'unknown_no_pairs'
 return dict(declared=len(records),paired=len(pairs),unpaired=len(records)-len(pairs),states=states,complete=complete,observed_status=status,complete_status=status if complete else 'unknown',observed_result=d,observed_presentation=pr,places=p,mode=m,records=records,scope='observed_paired_support_only')
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
