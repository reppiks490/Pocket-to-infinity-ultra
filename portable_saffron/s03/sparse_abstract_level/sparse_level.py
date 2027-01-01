"""Sparse equality preimage: isolated known matches plus adjacent observed edges only."""
import json,re,sys
from fractions import Fraction as F
from level_set import literal,solve
from level_display import present
STATES=('absent','null','blank','invalid','observed')
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'items','target','places','mode'} or not isinstance(o['items'],list) or not 1<=len(o['items'])<=64:raise ValueError('invalid schema/count')
 target=literal(o['target']);p,m=o['places'],o['mode']
 if type(p) is not int or not 0<=p<=32 or m not in ('half_even','half_up'):raise ValueError('invalid precision/mode')
 xs=[];ys=[];ids=set();records=[];states={s:0 for s in STATES}
 for row in o['items']:
  if not isinstance(row,dict) or not {'id','x'}<=set(row)<={'id','x','y'}:raise ValueError('invalid item')
  i=row['id'];x=literal(row['x'])
  if not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}',i) or i in ids or (xs and x<=xs[-1]):raise ValueError('invalid ID or nonincreasing point')
  ids.add(i);xs.append(x);raw=y=None
  if 'y' not in row:s='absent'
  else:
   v=row['y'];raw=json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
   if v is None:s='null'
   elif isinstance(v,str) and not v.strip():s='blank'
   else:
    try:y=literal(v);s='observed'
    except ValueError:s='invalid'
  ys.append(y);states[s]+=1
  records.append(dict(id=i,x=str(x),x_raw_json=json.dumps(row['x'],ensure_ascii=True),y=str(y) if y is not None else None,y_raw_json=raw,state=s))
 r=solve(xs,ys,target);pr=present(r,p,m);complete=states['observed']==len(xs)
 status='defined' if states['observed'] else 'unknown_no_observations'
 known_edges=sum(e['status']!='unknown' for e in r['edges'])
 return dict(declared=len(xs),observed=states['observed'],unavailable=len(xs)-states['observed'],states=states,complete=complete,observed_status=status,complete_status=status if complete else 'unknown',target=str(target),declared_edges=len(xs)-1,known_edges=known_edges,unknown_edges=len(xs)-1-known_edges,observed_result=r,observed_presentation=pr,places=p,mode=m,records=records,scope='known_vertices_and_adjacent_observed_edges_only')
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
