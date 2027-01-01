"""Typed sparse rounded-label compatibility, with incomplete evidence explicit."""
import re,json,sys
from preimage import interval
from compatibility import intersect
STATES=('absent','null','blank','invalid','observed')
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'items'} or not isinstance(o['items'],list) or not 1<=len(o['items'])<=64:raise ValueError('invalid schema/count')
 ids=set();rows=[];observed=[];states={s:0 for s in STATES}
 for item in o['items']:
  if not isinstance(item,dict) or not {'id'}<=set(item)<={'id','label'}:raise ValueError('invalid item schema')
  i=item['id']
  if not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}',i) or i in ids:raise ValueError('invalid/duplicate id')
  ids.add(i);r=dict(id=i,state='absent',raw_json=None,preimage=None)
  if 'label' in item:
   v=item['label'];r['raw_json']=json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
   if v is None:r['state']='null'
   elif isinstance(v,str) and not v.strip():r['state']='blank'
   elif isinstance(v,dict) and set(v)=={'display','places','mode'}:
    try:
     q=interval(v['display'],v['places'],v['mode']);r['preimage']=q;r['state']='observed';observed.append(dict(id=i,**q))
    except ValueError:r['state']='invalid'
   else:r['state']='invalid'
  states[r['state']]+=1;rows.append(r)
 s=intersect(observed);complete=len(observed)==len(rows)
 overall=s['status'] if complete or s['status']=='empty' else 'unknown'
 return dict(declared=len(rows),observed=len(observed),unavailable=len(rows)-len(observed),states=states,complete=complete,observed_intersection=s,complete_status=overall,records=rows,assumption='same_abstract_original')
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
