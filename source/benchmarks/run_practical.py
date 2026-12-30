import json,sys,math,pathlib,os
from pocket_executor import Executor,digest
from routing import recommendation
from workflow import run_workflow
def invalid_net(*a):raise AssertionError('Network prohibited')
e=Executor(invalid_net)
def checks(value,want):
 if isinstance(want,dict):
  assert isinstance(value,dict)
  for k,v in want.items():checks(value[k],v)
 elif isinstance(want,list):
  assert len(value)==len(want)
  for a,b in zip(value,want):checks(a,b)
 elif type(want) is float:assert math.isclose(value,want,rel_tol=1e-10,abs_tol=1e-10),(value,want)
 else:assert value==want,(value,want)
def run(c):
 o={'workflow_intents':c['steps']} if 'steps' in c else {'route_arguments':c['arguments']}
 p=recommendation(e,c['prompt'],o);assert p['attempted'] is False
 row={'id':c['id'],'domain':c['domain'],'recommendation':p,'result':None,'correct_ready':False}
 if c.get('public'):
  row['correct_ready']=p['status']=='PUBLIC_READ_NOT_SELECTED' and p['candidates'][0]['route']==c['route']
  q=recommendation(e,c['prompt'],{**o,'allow_public':True});assert q['status']=='MATCH_READY' and q['selected']==c['route'] and q['attempted'] is False
  row['authorized_plan']=q;row['public_evidence']='PLAN_ONLY_NO_FRESH_READ'
  return row
 if 'steps' in c:
  row['correct_ready']=p['status']=='INTENT_WORKFLOW_PLANNED'
  if row['correct_ready']:
   r=run_workflow(e,p['steps'],'execute');assert r['status']=='WORKFLOW_EXECUTED',r;checks(r['steps'][-1]['receipt']['result'],c['expect'])
   assert r['result_sha256']==digest(r['steps'])
   row['result']=r
  return row
 row['correct_ready']=p['status']=='MATCH_READY' and p['selected']==c['route']
 # Explicit assisted fallback demonstrates execution independently of raw router.
 q=recommendation(e,'route:'+c['route'],o);assert q['selected']==c['route'] and q['attempted'] is False
 r=e.run(c['route'],c['arguments'],'execute');assert r['status']=='EXECUTED';checks(r['result'],c['expect']);assert r['result_sha256']==digest(r['result'])
 row['explicit_fallback']=q;row['result']=r
 if c.get('paraphrase'):row['paraphrase']=recommendation(e,c['paraphrase'],o)
 return row
cases=json.load(open(os.environ.get('PRACTICAL_CASES',pathlib.Path(__file__).with_name('practical_cases.json'))))
rows=[run(c) for c in cases]
controls=[
 ('Send an email with our report',{},'OUT_OF_SCOPE'),('Delete a GitHub branch',{},'OUT_OF_SCOPE'),
 ('Find earthquake events',{},'PUBLIC_READ_NOT_SELECTED'),('route:math.summary',{},'NEEDS_INPUT'),
 ('route:dev.lock_diff',{'route_arguments':{'before':[]}},'NEEDS_INPUT'),
 ('Compare lockfiles without changing sources',{},'AMBIGUOUS'),
 ('catalog:skill:Serena',{},'REFERENCE_LOOKUP_REQUIRED'),
 ('Find private repository data',{},'OUT_OF_SCOPE')]
negative=[]
for q,o,w in controls:
 r=recommendation(e,q,o);assert r['status']==w,(q,r['status'],w);assert r['attempted'] is False
 negative.append({'query':q,'options':o,'expected':w,'result':r})
report={'cases':rows,'controls':negative,'summary':{'local_direct_ready':sum(x['correct_ready'] for x in rows if x['id'].startswith('D')),'local_workflow_ready':sum(x['correct_ready'] for x in rows if x['id'].startswith('W')),'public_gated_plans':sum(x['correct_ready'] for x in rows if x['id'].startswith('P')),'local_results_verified':sum(x['result'] is not None for x in rows),'paraphrase_correct':sum(x.get('paraphrase',{}).get('selected')==c.get('route') for x,c in zip(rows,cases) if c.get('paraphrase')),'paraphrase_total':sum(bool(c.get('paraphrase')) for c in cases)}}
print(json.dumps(report,indent=2))
