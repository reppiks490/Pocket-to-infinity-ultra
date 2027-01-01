"""Conditional delivery observation coverage for synthetic ordinary allocation."""
import hashlib,json,sys,math
from pathlib import Path
from fractions import Fraction
PIN='daae3dcd71f6332344c65cb7593d4fabbf8056822310ad14b85bd826b6bcae42'
if hashlib.sha256(Path(__file__).with_name('capped_allocate.py').read_bytes()).hexdigest()!=PIN:raise ValueError('allocation source mismatch')
from capped_allocate import allocate,need,unique
def audit(a):
 need(type(a) is dict and set(a)=={'plan','observations'},'schema')
 plan=allocate(a['plan']);obs=a['observations'];need(type(obs) is list and len(obs)<=500,'observation bound')
 ids={r['id'] for r in plan['rows']};by={}
 for o in obs:
  need(type(o) is dict and {'id'}<=set(o)<={'id','delivered'},'observation schema')
  k=o['id'];need(type(k) is str and k in ids and k not in by,'observation identity')
  if 'delivered' in o:
   v=o['delivered'];need(v is None or type(v) in (bool,str,int,float),'scalar required')
   if type(v) is str:need(len(v)<=128,'text length')
   if type(v) is float:need(math.isfinite(v),'finite scalar required')
  by[k]=o
 rows=[];count=known=short=surplus=unknown_plan=known_plan=0
 for p in plan['rows']:
  k=p['id'];o=by.get(k);v=o.get('delivered') if o is not None else None;target=p['allocated']
  state='absent' if o is None else 'missing' if 'delivered' not in o else 'null' if v is None else 'blank' if type(v) is str and not v.strip() else 'observed' if type(v) is int and 0<=v<=p['maximum'] else 'invalid'
  result=dict(id=k,allocated=target,maximum=p['maximum'],state=state,observed_delivered=None,shortfall=None,surplus=None)
  if o is not None:result['observation']=o
  if state=='observed':
   count+=1;known+=v;known_plan+=target;ss=max(0,target-v);sp=max(0,v-target);short+=ss;surplus+=sp
   result.update(observed_delivered=v,shortfall=ss,surplus=sp)
  else:unknown_plan+=target
  rows.append(result)
 total=plan['total']
 return dict(plan=plan,rows=rows,summary=dict(declared_count=len(rows),observed_count=count,known_delivered=known if count else None,observed_plan_units=known_plan,unobserved_plan_units=unknown_plan,known_shortfall=short if count else None,known_surplus=surplus if count else None,shortfall_min=short,shortfall_max=short+unknown_plan,plan_unit_coverage=str(Fraction(known_plan,total)) if total else None),scope='Conditional unknown delivery assumed between zero and declared maximum; no imputation, no actual inventory claim.')
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound')
  print(json.dumps(audit(json.loads(s,object_pairs_hook=unique)),sort_keys=True,indent=2,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
