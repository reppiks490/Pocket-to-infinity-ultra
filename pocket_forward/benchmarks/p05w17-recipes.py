"""Actual named-output recipe executions with hand-calculated independent cases."""
import json,copy,hashlib
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
examples=json.load(open('galaxy/examples.json'));cases=[]
def add(id,q,recipe,inputs,expected,explicit=False):
 cases.append({'id':id,'query':q,'recipe':recipe,'options':{'task_recipe':{'inputs':inputs,**({'recipe_id':recipe} if explicit else {})}},'expected':expected})
import math
m={**examples['geometry.mesh_affine_transform'],'faces':examples['geometry.closed_mesh_metrics']['faces'],'density':6}
add('C1','Calculate CAD mesh transformed mass volume normals','transformed-mesh-review',m,{'original_metrics':{'volume':1/6,'faces':4},'transform':{'determinant':8,'orientation_reversed':False},'transformed_metrics':{'volume':8/6,'centroid':[1.5,2.5,3.5]},'mass_properties':{'mass_kg':8,'centroid_m':[1.5,2.5,3.5]},'normals':{'face_areas':[2,2,2,2*math.sqrt(3)]}})
add('C2','Review affine mesh geometry mass','transformed-mesh-review',{**m,'matrix':[[-1,0,0],[0,1,0],[0,0,1]]},{'original_metrics':{'volume':1/6},'transform':{'determinant':-1,'orientation_reversed':True},'transformed_metrics':{'__status__':'STEP_UNAVAILABLE'},'mass_properties':{'__status__':'STEP_UNAVAILABLE'},'normals':{'__status__':'STEP_UNAVAILABLE'}})
meta={'effects':[0,2],'standard_errors':[1,1],'confidence_percent':95};add('M1','Meta-analysis studies effect heterogeneity fixed random','meta-effect-review',meta,{'heterogeneity':{'df':1,'q':2,'i_squared':.5,'tau_squared':1},'fixed_effect':{'estimate':1,'standard_error':1/math.sqrt(2),'tau_squared':0},'random_effect':{'estimate':1,'standard_error':1,'tau_squared':1}})
add('M2','Compare study estimates random effects meta analysis','meta-effect-review',{**meta,'effects':[2,2]},{'heterogeneity':{'q':0,'i_squared':0,'tau_squared':0},'fixed_effect':{'estimate':2,'standard_error':1/math.sqrt(2)},'random_effect':{'estimate':2,'standard_error':1/math.sqrt(2),'tau_squared':0}})
data={'rows':[{'g':'a','state':'open','qty':2},{'g':'a','state':'O','qty':-1}],'domains':{'state':['open','closed']},'allow_missing':False,'bounds':{'qty':{'min':0,'max':100,'allow_missing':False,'allow_null':False}},'expected_rows':[{'g':'a','total':1}],'group_keys':['g'],'value':'qty','expected_value':'total','tolerance':0}
add('D1','Data quality audit domain bounds reconciliation','data-quality-reconciliation',data,{'domain_audit':{'valid':False,'accepted_indices':[0]},'bounds_audit':{'valid':False,'accepted_indices':[0]},'total_audit':{'balanced':True,'rows':[{'observed_sum':1,'expected':1,'delta':0}]},'domain_csv':'row,column,reason\n1,state,OUTSIDE_DOMAIN\n','bounds_csv':'row,column,reason\n1,qty,BELOW_MIN\n','totals_csv':'group_1,row_count,observed_sum,expected,delta,status\na,2,1,1,0,BALANCED\n'})
sql={**examples['dev.sqlite_group_report'],'rows':[{'id':1,'category':'A','units':10}],'order_by':[{'column':'units','direction':'DESC'}],'rank_alias':'row_number','top_n':2}
add('S1','Build SQLite grouped report query kit','sqlite-grouped-report-kit',sql,{'ddl':{'executed':False,'statements':['CREATE TABLE "inventory" ("id" INTEGER NOT NULL, "category" TEXT, "units" INTEGER, PRIMARY KEY ("id")) STRICT;']},'insert_template':{'executed':False,'parameters':[[1,'A',10]]},'grouped_report':{'executed':False,'parameters':[1,20],'output_columns':['category','row_count','total_units']},'ranked_query':{'executed':False,'parameters':[2,20],'output_columns':['id','category','units','row_number']}})
tree=examples['graph.tree_path_queries'];add('G1','Tree ancestry path distance report','weighted-tree-report',tree,{'paths':{'queries':[{'weighted_distance':7,'ancestor':1},{'weighted_distance':9,'ancestor':0},{'weighted_distance':5,'ancestor':1}]},'grouped_distances':{'rows':[{'group_1':1,'sum':12,'observed':2},{'group_1':0,'sum':9,'observed':1}]},'paths_csv':'left,right,ancestor,weighted_distance\n3,4,1,7\n2,4,0,9\n1,3,1,5\n','groups_csv':'group_1,measure,observed,sum\n1,weighted_distance,2,12\n0,weighted_distance,1,9\n'})
pair=examples['optimize.mutual_pairing_plan'];csv='left,right,value\n0,2,10\n1,3,9\n'
add('P1','Weighted mutual pairing compatibility plan','mutual-pairing-report',pair,{'pairing':{'total_value':19,'pair_count':2},'unmatched':[4],'selection_csv':csv,'report_digest':hashlib.sha256(csv.encode()).hexdigest()})
def checks(v,w):
 if isinstance(w,dict):
  for k,x in w.items():checks(v[k],x)
 elif isinstance(w,list):
  assert len(v)==len(w),(v,w)
  for a,b in zip(v,w):checks(a,b)
 elif type(w) in (int,float):assert type(v) in (int,float) and math.isclose(v,w,rel_tol=1e-10,abs_tol=1e-10),(v,w)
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
 ('CAD mesh transform mass or meta analysis effect heterogeneity',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_AMBIGUOUS'),
 ('Make a project',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_NO_MATCH'),
 ('CAD mesh transform mass',{'task_recipe':{'inputs':{**m,'density':True}}},'TASK_RECIPE_NEEDS_INPUT'),
 ('CAD mesh transform mass',{'task_recipe':{'inputs':{**m,'faces':[]}}},'TASK_RECIPE_PLAN_REFUSED'),
 ('Meta analysis effect heterogeneity',{'task_recipe':{'inputs':{**meta,'standard_errors':[0,1]}}},'TASK_RECIPE_PLAN_REFUSED'),
 ('SQLite grouped report query',{'task_recipe':{'inputs':{**sql,'limit':0}}},'TASK_RECIPE_PLAN_REFUSED'),
 ('Tree path distance report',{'task_recipe':{'inputs':{**tree,'queries':[[0,99]]}}},'TASK_RECIPE_PLAN_REFUSED'),
 ('Weighted mutual pairing compatibility',{'task_recipe':{'inputs':{'edges':[{'$ref':'x','path':''}]}}},'TASK_RECIPE_REFUSED'),
 ('Weighted mutual pairing compatibility',{'task_recipe':{'inputs':{'api_key':'inert'}}},'REFUSED'),
 ('Send an email about tree path distance report',{'task_recipe':{'inputs':{}}},'OUT_OF_SCOPE'),
 ('Do not calculate tree path distance',{'task_recipe':{'inputs':{}}},'AMBIGUOUS'),
 ('Anything',{'task_recipe':{'inputs':{},'recipe_id':'unknown'}},'TASK_RECIPE_NO_MATCH')]
negative=[]
for q,o,want in controls:
 p=recommendation(e,q,o);assert p['status']==want,(q,p,want);assert p['attempted'] is False and p.get('steps',[])==[];negative.append([q,o,want,p])
report={'results':results,'controls':negative,'summary':{'recipes':len(set(c['recipe']for c in cases)),'workflows':len(results),'named_outputs':sum(len(x['receipt']['outputs'])for x in results),'available_outputs':sum(y['status']=='AVAILABLE'for x in results for y in x['receipt']['outputs']),'controls':len(negative)}}
print(json.dumps(report,indent=2))
