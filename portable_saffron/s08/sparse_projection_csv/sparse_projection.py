"""Sparse paired abstract vector decomposition; observed subspace is not full vector."""
import re,json,sys
from fractions import Fraction as F
from projection import literal,decompose
from display import present
STATES=('absent','null','blank','invalid','observed')
def val(row,k):
 if k not in row:return 'absent',None,None
 x=row[k];raw=json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
 if x is None:return 'null',raw,None
 if isinstance(x,str) and not x.strip():return 'blank',raw,None
 try:return 'observed',raw,str(literal(x))
 except ValueError:return 'invalid',raw,None
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'items','places','mode'} or not isinstance(o['items'],list) or not 1<=len(o['items'])<=32:raise ValueError('invalid schema/count')
 p=o['places'];m=o['mode']
 if type(p) is not int or not 0<=p<=32 or m not in ('half_even','half_up'):raise ValueError('invalid precision/mode')
 ids=set();rows=[];positions=[];v=[];a=[];states={k:{s:0 for s in STATES} for k in ('vector','axis')}
 for row in o['items']:
  if not isinstance(row,dict) or not {'id'}<=set(row)<={'id','vector','axis'}:raise ValueError('invalid item schema')
  i=row['id']
  if not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}',i) or i in ids:raise ValueError('invalid/duplicate id')
  ids.add(i);r=dict(id=i,projection=None,residual=None,presentation=None)
  for k in ('vector','axis'):
   s,raw,x=val(row,k);states[k][s]+=1;r[k+'_state']=s;r[k+'_raw_json']=raw;r[k]=x
  r['paired']=r['vector'] is not None and r['axis'] is not None
  if r['paired']:positions.append(len(rows));v.append(F(r['vector']));a.append(F(r['axis']))
  rows.append(r)
 complete=len(v)==len(rows);metrics=None;presentation=None;status='unknown_no_pairs'
 if v:
  d=decompose(v,a);status=d['status'];pr=present(dict(vector=list(map(str,v)),axis=list(map(str,a)),**d),p,m)
  metrics={k:w for k,w in d.items() if k not in ('projection','residual')}
  presentation={k:w for k,w in pr.items() if k!='rows'}
  for j,i in enumerate(positions):
   rows[i]['presentation']=pr['rows'][j]
   if d['projection'] is not None:rows[i]['projection']=d['projection'][j];rows[i]['residual']=d['residual'][j]
 return dict(declared=len(rows),paired=len(v),unpaired=len(rows)-len(v),states=states,complete=complete,observed_status=status,complete_status=status if complete else 'unknown',observed_metrics=metrics,observed_presentation=presentation,places=p,mode=m,records=rows,scope='observed_paired_subspace_only')
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(b)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
