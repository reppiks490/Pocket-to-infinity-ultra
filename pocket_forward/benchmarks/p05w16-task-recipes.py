"""Actual named-output recipe executions with hand-calculated independent cases."""
import json,copy,hashlib
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
examples=json.load(open('galaxy/examples.json'));cases=[]
def add(id,q,recipe,inputs,expected,explicit=False):
 cases.append({'id':id,'query':q,'recipe':recipe,'options':{'task_recipe':{'inputs':inputs,**({'recipe_id':recipe} if explicit else {})}},'expected':expected})
def hashed(csv):return hashlib.sha256(csv.encode()).hexdigest()
t=examples['optimize.budgeted_test_selection'];tc='test,duration\n0,2\n2,1\n'
add('T1','Select test requirements coverage under duration budget','test-budget-report',t,{'coverage_plan':{'total_weight':9,'total_duration':3,'covered_requirements':[0,1,2],'uncovered_requirements':[],'scope':'DECLARED_COVERAGE_NOT_TEST_EXECUTION'},'selection_csv':tc,'report_digest':hashed(tc)})
tc0='test,duration\n'
add('T2','Verification coverage duration budget','test-budget-report',{**t,'budget':0},{'coverage_plan':{'total_weight':0,'covered_requirements':[],'uncovered_requirements':[0,1,2]},'selection_csv':tc0,'report_digest':hashed(tc0)})
svc=examples['optimize.service_recovery_selection'];sc='repair,service,cost\n0,0,2\n'
add('S1','Review service outage recovery budget','service-recovery-review',svc,{'current_model':{'active':[3],'inactive':[0,1,2]},'hypothetical_plan':{'total_weight':17,'added_weight':16,'total_cost':2,'newly_active':[0,1,2],'scope':'HYPOTHETICAL_REPAIR_PLAN_ONLY'},'selection_csv':sc,'report_digest':hashed(sc)})
sc0='repair,service,cost\n'
add('S2','Dependency service repair availability','service-recovery-review',{**svc,'budget':0},{'current_model':{'active':[3]},'hypothetical_plan':{'total_weight':1,'added_weight':0,'total_cost':0,'newly_active':[]},'selection_csv':sc0,'report_digest':hashed(sc0)})
pr=examples['optimize.dependency_closed_selection'];pc='project,cost,benefit\n0,2,1\n1,2,8\n'
add('P1','Project portfolio prerequisites budget selection','prerequisite-portfolio-report',pr,{'portfolio':{'total_cost':4,'total_benefit':9},'selection_csv':pc,'report_digest':hashed(pc)})
pc0='project,cost,benefit\n'
add('P2','Project dependencies portfolio budget','prerequisite-portfolio-report',{**pr,'budget':0},{'portfolio':{'total_cost':0,'total_benefit':0},'selection_csv':pc0,'report_digest':hashed(pc0)})
writer={'id':{'type':'integer','required':True,'nullable':False}};reader={'id':{'type':'integer','required':True,'nullable':False},'name':{'type':'string','required':True,'nullable':False}}
mi={'rows':[{'id':1}],'writer_schema':writer,'reader_schema':reader,'writer_allow_extra':False,'reader_allow_extra':False};mc='row,field,code\n0,name,MISSING\n'
add('M1','Review schema writer reader migration compatibility','schema-migration-review',mi,{'compatibility':{'compatible':False},'writer_validation':{'valid':True},'reader_validation':{'valid':False,'error_count':1},'reader_issues_csv':mc,'report_digest':hashed(mc)})
mc0='row,field,code\n'
add('M2','Schema writer reader compatibility','schema-migration-review',{**mi,'reader_schema':writer},{'compatibility':{'compatible':True},'writer_validation':{'valid':True},'reader_validation':{'valid':True,'error_count':0},'reader_issues_csv':mc0,'report_digest':hashed(mc0)})
sch={**writer,'s':{'type':'string','required':True,'nullable':False}};delta={'rows':[{'id':1,'s':'a'}],'keys':['id'],'changes':[{'before':{'id':1,'s':'a'},'after':{'id':1,'s':'b'}}],'schema':sch,'allow_extra':False,'report_columns':['id','s']};dc='id,s\n1,b\n'
add('D1','Validate guarded row update schema','guarded-row-update',delta,{'before_validation':{'valid':True},'proposed_changes':{'rows':[{'id':1,'s':'b'}],'updated':1},'after_validation':{'valid':True},'validated_csv':dc,'report_digest':hashed(dc)})
add('D2','Table changes schema validation','guarded-row-update',{**delta,'changes':[{'before':{'id':1,'s':'a'},'after':{'id':1,'s':7}}]},{'before_validation':{'valid':True},'proposed_changes':{'rows':[{'id':1,'s':7}],'updated':1},'after_validation':{'valid':False,'error_count':1},'validated_csv':{'__status__':'STEP_UNAVAILABLE'},'report_digest':{'__status__':'STEP_UNAVAILABLE'}})
def checks(v,w):
 if isinstance(w,dict):
  for k,x in w.items():checks(v[k],x)
 elif isinstance(w,list):
  assert len(v)==len(w),(v,w)
  for a,b in zip(v,w):checks(a,b)
 else:assert v==w,(v,w)
results=[]
for c in cases:
 p=recommendation(e,c['query'],c['options']);assert p['status']=='TASK_RECIPE_PLANNED' and p['recipe_id']==c['recipe'] and p['attempted'] is False,p
 w=run_workflow(e,p['steps'],'execute',p['controls']);assert w['status']=='WORKFLOW_EXECUTED',w
 outputs={x['name']:x for x in w['outputs']};assert set(outputs)==set(c['expected'])
 for name,expected in c['expected'].items():
  if isinstance(expected,dict) and '__status__'in expected:assert outputs[name]['status']==expected['__status__']
  else:assert outputs[name]['status']=='AVAILABLE';checks(outputs[name]['value'],expected)
 results.append({'case':c,'plan':p,'receipt':w})
controls=[
 ('Test coverage budget or service outage recovery budget',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_AMBIGUOUS'),
 ('Make a project',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_NO_MATCH'),
 ('Test coverage budget',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_NEEDS_INPUT'),
 ('Test coverage budget',{'task_recipe':{'inputs':{**t,'budget':True}}},'TASK_RECIPE_NEEDS_INPUT'),
 ('Schema writer reader migration',{'task_recipe':{'inputs':{**mi,'reader_allow_extra':1}}},'TASK_RECIPE_NEEDS_INPUT'),
 ('Test coverage budget',{'task_recipe':{'inputs':{**t,'budget':-1}}},'TASK_RECIPE_PLAN_REFUSED'),
 ('Table changes schema validation',{'task_recipe':{'inputs':{**delta,'changes':[{'before':{'id':1,'s':'stale'},'after':{'id':1,'s':'b'}}]}}},'TASK_RECIPE_PLAN_REFUSED'),
 ('Test coverage budget',{'task_recipe':{'inputs':{'tests':[{'$ref':'x','path':''}]}}},'TASK_RECIPE_REFUSED'),
 ('Test coverage budget',{'task_recipe':{'inputs':{'api_key':'inert'}}},'REFUSED'),
 ('Send an email about test coverage budget',{'task_recipe':{'inputs':{}}},'OUT_OF_SCOPE'),
 ('Do not test coverage budget',{'task_recipe':{'inputs':{}}},'AMBIGUOUS'),
 ('Anything',{'task_recipe':{'inputs':{},'recipe_id':'unknown'}},'TASK_RECIPE_NO_MATCH')]
negative=[]
for q,o,want in controls:
 p=recommendation(e,q,o);assert p['status']==want,(q,p,want);assert p['attempted'] is False and p.get('steps',[])==[];negative.append([q,o,want,p])
report={'results':results,'controls':negative,'summary':{'recipes':len(set(c['recipe']for c in cases)),'workflows':len(results),'named_outputs':sum(len(x['receipt']['outputs'])for x in results),'available_outputs':sum(y['status']=='AVAILABLE'for x in results for y in x['receipt']['outputs']),'controls':len(negative)}}
print(json.dumps(report,indent=2))
