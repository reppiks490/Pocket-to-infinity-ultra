"""Coverage-qualified abstract concentration; no imputation."""
import json,re,sys
from fractions import Fraction as F
from concentration import literal,measure
from concentration_display import present
STATES=('absent','null','blank','invalid','observed')
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'items','places','mode'} or not isinstance(o['items'],list) or not 1<=len(o['items'])<=64:raise ValueError('invalid schema/count')
 p,m=o['places'],o['mode']
 if type(p) is not int or not 0<=p<=32 or m not in ('half_even','half_up'):raise ValueError('invalid precision/mode')
 ids=set();rows=[];v=[];states={s:0 for s in STATES}
 for x in o['items']:
  if not isinstance(x,dict) or not {'id'}<=set(x)<={'id','value'}:raise ValueError('invalid item')
  i=x['id']
  if not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}',i) or i in ids:raise ValueError('invalid/duplicate id')
  ids.add(i);raw=None;val=None
  if 'value' not in x:s='absent'
  else:
   z=x['value'];raw=json.dumps(z,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
   if z is None:s='null'
   elif isinstance(z,str) and not z.strip():s='blank'
   else:
    try:val=literal(z);s='observed';v.append(val)
    except ValueError:s='invalid'
  states[s]+=1;rows.append(dict(id=i,state=s,raw_json=raw,value=str(val) if val is not None else None))
 r=measure(v) if v else None;pr=present(r,p,m) if r else None;complete=len(v)==len(rows)
 return dict(declared=len(rows),observed=len(v),unavailable=len(rows)-len(v),states=states,complete=complete,observed_status=r['status'] if r else 'unknown_no_observations',complete_status=r['status'] if complete else 'unknown',observed_result=r,observed_presentation=pr,places=p,mode=m,records=rows,scope='observed_values_only')
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
