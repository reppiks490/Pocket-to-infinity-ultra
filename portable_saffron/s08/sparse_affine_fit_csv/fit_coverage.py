"""Complete-pair descriptive fit coverage: no imputation, stable original row identity."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from affine_fit import fit,need,num,unique
PIN='291b144acef20893735d80d93bff21f99bd774dbda2672e76f265d1fb0a7bfef'
def state(row,key):
 if key not in row:return dict(state='absent')
 v=row[key]
 if v is None:return dict(state='null',raw=None)
 if type(v) is str and not v.strip():return dict(state='blank',raw=v)
 try:q=num(v)
 except ValueError:return dict(state='invalid',raw=v)
 return dict(state='observed',raw=v,exact=str(q))
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('affine_fit.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d) is dict and set(d)=={'rows','tolerance'} and type(d['rows']) is list and 1<=len(d['rows'])<=500,'schema/row bound');need(num(d['tolerance'])>=0,'negative tolerance')
 rows=[];complete=[];indices=[];coverage={}
 for i,row in enumerate(d['rows']):
  need(type(row) is dict and set(row)<={'x','y','role'} and row.get('role') in ('fit','check'),'row schema/role')
  v=dict(index=i,role=row['role'],x=state(row,'x'),y=state(row,'y'));v['complete']=v['x']['state']==v['y']['state']=='observed';rows.append(v)
  if v['complete']:indices.append(i);complete.append(row)
 for role in ('fit','check'):
  group=[v for v in rows if v['role']==role];n=len(group);x=sum(v['x']['state']=='observed' for v in group);y=sum(v['y']['state']=='observed' for v in group);c=sum(v['complete'] for v in group)
  coverage[role]=dict(declared=n,observed_x=x,observed_y=y,complete_pairs=c,pair_fraction=str(F(c,n)) if n else None)
 eligible=[r for r in complete if r['role']=='fit'];result=None;reason=None
 if len(eligible)<2:reason='insufficient complete fit pairs'
 elif len({num(r['x']) for r in eligible})<2:reason='constant complete fit x'
 else:
  result=fit(dict(rows=complete,tolerance=d['tolerance']))
  for v,i in zip(result['rows'],indices):v['index']=i
 return dict(rows=rows,coverage=coverage,fit=result,status='available_on_complete_pairs' if result else 'unavailable',reason=reason,tolerance=str(num(d['tolerance'])),scope='Complete reported pairs only; no imputation. Fit and check denominators separate; no inferred prediction or physical claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
