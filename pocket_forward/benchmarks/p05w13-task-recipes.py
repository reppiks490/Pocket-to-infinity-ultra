"""Actual named-output recipe executions with hand-calculated independent cases."""
import json,copy,hashlib
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
examples=json.load(open('galaxy/examples.json'));cases=[]
def add(id,q,recipe,inputs,expected,explicit=False):
 cases.append({'id':id,'query':q,'recipe':recipe,'options':{'task_recipe':{'inputs':inputs,**({'recipe_id':recipe} if explicit else {})}},'expected':expected})
dep={'before':[['lib','1.0.0','old']],'after':[['lib','1.0.1','new']],'packages':['app','lib','test'],'dependencies':[['app','lib','runtime'],['test','lib','dev']],'changed':['lib'],'scopes':['runtime']}
add('D1','Review package lockfile upgrade impact','dependency-release-review',dep,{'lock_changes':{'version_changed':['lib']},'impact':{'affected':[{'package':'app','distance':1},{'package':'lib','distance':0}],'unaffected':['test']},'csv':'package,distance,via,root\napp,1,lib,lib\nlib,0,,lib\n'})
b=[{'kind':'doi','value':'10.1000/a'},{'kind':'doi','value':'10.1000/b'}];dates={'citations':[{'citing':b[0],'cited':b[1],'citing_published':'2025-01','cited_published':'2024'}],'bibliography':b,'known':b[:1]}
add('R1','Audit citation publication dates','research-date-audit',dates,{'dates':{'citations':[{'status':'cited_declared_before_citing'}]},'coverage':{'unique_total':2,'unique_resolved':1},'csv':'index,citing,cited,status\n0,doi:10.1000/a,doi:10.1000/b,cited_declared_before_citing\n'})
g={'rows':[{'dept':'A','v':2},{'dept':'A','v':4},{'dept':'B','v':None}],'group_keys':['dept'],'value_columns':['v'],'report_columns':['group_1','measure','observed','nulls','sum']};gc='group_1,measure,observed,nulls,sum\nA,v,2,0,6\nB,v,0,1,\n'
add('G1','Grouped numeric totals report','numeric-group-report',g,{'profile':{'row_count':3},'report':{'rows':[{'group_1':'A','sum':6,'mean':3},{'group_1':'B','nulls':1,'sum':None}]},'csv':gc,'report_digest':hashlib.sha256(gc.encode()).hexdigest()})
a='a b';b2='a bc';h=lambda t:hashlib.sha256(t.encode()).hexdigest();dc='version,words,characters,sha256\nbefore,2,3,'+h(a)+'\nafter,2,4,'+h(b2)+'\n'
add('T1','Compare document revisions and versions','document-version-review',{'before':a,'after':b2},{'before_metrics':{'words':2,'characters':3},'after_metrics':{'words':2,'characters':4},'edit_distance':{'distance':1},'csv':dc})
port=examples['optimize.workstream_option_plan'];batch=examples['optimize.ordered_batch_plan']
add('P1','Workstream resource capacity selection plan','workstream-portfolio-report',{'portfolio':port},{'feasible':True,'total_benefit':9,'used_resources':[5,4],'csv':'workstream,option,benefit\n0,1,4\n1,0,5\n'})
batchcsv='start_index,end_exclusive,dispatch_time,total_weight,setup_cost,waiting_cost,batch_cost\n0,2,2,4,5,2,7\n2,3,4,3,5,0,5\n'
add('B1','Batch consolidation plan with deadlines','ordered-batch-report',{'batch_problem':batch},{'feasible':True,'total_cost':12,'csv':batchcsv})
add('B2','Schedule batches to meet due deadlines','ordered-batch-report',{'batch_problem':{**batch,'capacity':1}},{'feasible':False,'total_cost':None,'csv':{'__status__':'STEP_UNAVAILABLE'}})
badport={'capacities':[0,0],'groups':[[{'usage':[1,1],'benefit':1}]]}
add('P2','Select portfolio options with resources and benefit','workstream-portfolio-report',{'portfolio':badport},{'feasible':False,'total_benefit':None,'used_resources':[],'csv':{'__status__':'STEP_UNAVAILABLE'}})
for c,q in list(zip(cases[:4],['Package dependency release affected analysis','Review chronology of citations','Numeric group summary','Document draft revision comparison'])):
 add(c['id']+'B',q,c['recipe'],c['options']['task_recipe']['inputs'],c['expected'])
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
 ('Compare document revision or audit citation chronology',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_AMBIGUOUS'),
 ('Make a project',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_NO_MATCH'),
 ('Create ordered batch plan and deadline',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_NEEDS_INPUT'),
 ('Numeric group summary',{'task_recipe':{'inputs':{'rows':3,'group_keys':[],'value_columns':[],'report_columns':[]}}},'TASK_RECIPE_NEEDS_INPUT'),
 ('Review citation chronology',{'task_recipe':{'inputs':{'citations':[{'$ref':'x','path':''}],'bibliography':[],'known':[]}}},'TASK_RECIPE_REFUSED'),
 ('Review citation chronology',{'task_recipe':{'inputs':{'api_key':'inert'}}},'REFUSED'),
 ('Send an email about citation chronology audit',{'task_recipe':{'inputs':{}}},'OUT_OF_SCOPE'),
 ('Do not compare document versions',{'task_recipe':{'inputs':{}}},'AMBIGUOUS'),
 ('route:dev.lock_diff',{'task_recipe':{'inputs':{}}},'REFUSED'),
 ('Anything',{'task_recipe':{'inputs':{},'recipe_id':'unknown'}},'TASK_RECIPE_NO_MATCH'),
 ('Anything',{'task_recipe':{'inputs':{}},'allow_public':True},'REFUSED')]
negative=[]
for q,o,want in controls:
 p=recommendation(e,q,o);assert p['status']==want,(q,p,want);assert p['attempted'] is False and p.get('steps',[])==[];negative.append([q,o,want,p])
report={'results':results,'controls':negative,'summary':{'recipes':len(set(c['recipe']for c in cases)),'workflows':len(results),'named_outputs':sum(len(x['receipt']['outputs'])for x in results),'available_outputs':sum(y['status']=='AVAILABLE'for x in results for y in x['receipt']['outputs']),'controls':len(negative)}}
print(json.dumps(report,indent=2))
