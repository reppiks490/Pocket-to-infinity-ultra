"""Separate observation-state ledger for abstract affine coordinates."""
import json,re,sys
from fractions import Fraction as F
from affine import rational,matrix,apply,determinant,inverse,strs
from display import present
STATES=('absent','null','blank','invalid','observed')
def value(row,k):
 if k not in row:return 'absent',None,None
 v=row[k];raw=json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
 if v is None:return 'null',raw,None
 if isinstance(v,str) and not v.strip():return 'blank',raw,None
 try:return 'observed',raw,str(rational(v))
 except ValueError:return 'invalid',raw,None
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'matrix','items','places','mode'}:raise ValueError('invalid schema')
 m=matrix(o['matrix']);d=determinant(m);iv=inverse(m)
 items=o['items']
 if not isinstance(items,list) or not 1<=len(items)<=64:raise ValueError('1..64 items required')
 totals={k:{s:0 for s in STATES} for k in ('x','y')};rows=[];positions=[];out=[];ids=set()
 for row in items:
  if not isinstance(row,dict) or not {'id'}<=set(row)<={'id','x','y'}:raise ValueError('invalid item schema')
  ident=row['id']
  if not isinstance(ident,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}',ident) or ident in ids:raise ValueError('invalid or duplicate id')
  ids.add(ident);r={'id':ident};p=[]
  for k in ('x','y'):
   state,raw,v=value(row,k);totals[k][state]+=1;r[k+'_state']=state;r[k+'_raw_json']=raw;r[k]=v;p.append(v)
  r['transformed']=None;r['display']=None;r['display_minus_exact']=None
  if all(v is not None for v in p):
   p=list(map(F,p));q=list(map(str,apply(m,p)));r['transformed']=q;positions.append(len(rows));out.append(q)
  rows.append(r)
 p=present(out,o['places'],o['mode'])
 for i,r in zip(positions,p['rows']):rows[i]['display']=r['display'];rows[i]['display_minus_exact']=r['display_minus_exact']
 collisions=[dict(display=c['display'],ids=[rows[positions[i]]['id'] for i in c['indices']]) for c in p['display_collisions']]
 return dict(matrix=strs(m),determinant=str(d),orientation='preserved' if d>0 else 'reversed' if d<0 else 'collapsed',inverse=strs(iv) if iv is not None else None,declared=len(rows),complete=len(out),incomplete=len(rows)-len(out),coordinate_states=totals,places=p['places'],mode=p['mode'],distinct_exact_points=p['distinct_exact_points'],distinct_display_points=p['distinct_display_points'],display_collisions=collisions,records=rows)
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
