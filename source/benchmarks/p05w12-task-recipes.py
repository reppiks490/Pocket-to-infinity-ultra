"""Actual named-output recipe executions with hand-calculated independent cases."""
import json,copy,hashlib
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
examples=json.load(open('galaxy/examples.json'));cases=[]
def add(id,q,recipe,inputs,expected,explicit=False):
 cases.append({'id':id,'query':q,'recipe':recipe,'options':{'task_recipe':{'inputs':inputs,**({'recipe_id':recipe} if explicit else {})}},'expected':expected})
add('C1','Profile my CSV schema and group counts','csv-profile',{'csv_text':'item,qty\nA,3\nB,5\nA,2\n','group_key':'item'},{'columns':['item','qty'],'profile':{'row_count':3},'counts':[{'value':'A','count':2},{'value':'B','count':1}]})
old=copy.deepcopy(examples['dev.openapi_skeleton']);new=copy.deepcopy(old);new['endpoints'][0]['parameters'].append({'name':'detail','in':'query','type':'boolean','required':True})
add('A1','Review my API migration and validate the old request','api-migration',{'before':old,'after':new,'request_method':'GET','request_path':'/items/{id}','path_parameters':{'id':'A'},'query_parameters':{},'request_body':None},{'new_contract':{'openapi':'3.1.0'},'changes':{'review_required':True,'changed_operations':[{'path':'/items/{id}','method':'GET','changes':[{'field':'parameters','name':'query:detail','before':None,'after':{'type':'boolean','required':True}}]}]},'request_review':{'valid':False,'issues':[{'location':'query','name':'detail','code':'MISSING'}],'request_dispatched':False}})
staff={'demand':[1,1],'workers':[[{'coverage':[0,0],'cost':0},{'coverage':[1,0],'cost':2}],[{'coverage':[0,1],'cost':3},{'coverage':[1,1],'cost':4}]]}
add('S1','Prepare a staffing coverage plan report','staffing-report',{'staffing':staff},{'feasible':True,'cost':4,'coverage':[1,1],'csv':'worker,pattern,cost\n0,0,0\n1,1,4\n'})
add('S2','Prepare a staffing coverage plan report','staffing-report',{'staffing':{**staff,'demand':[3,3]}},{'feasible':False,'cost':None,'coverage':[],'csv':{'__status__':'STEP_UNAVAILABLE'}})
inv={'demand':[1,1,1],'initial_stock':0,'max_stock':3,'terminal_stock':0,'order_capacity':[3,3,3],'unit_cost':[1,2,3],'setup_cost':[1,1,1],'holding_cost':[0,0,0]}
add('I1','Create inventory replenishment plan with cost report','inventory-report',{'inventory':inv},{'feasible':True,'cost':4,'schedule':[{'order':3,'ending_stock':2},{'order':0,'ending_stock':1},{'order':0,'ending_stock':0}],'csv':'period,order,demand,ending_stock\n0,3,1,2\n1,0,1,1\n2,0,1,0\n'})
add('I2','Create inventory replenishment plan with cost report','inventory-report',{'inventory':{**inv,'order_capacity':[0,0,0]}},{'feasible':False,'cost':None,'schedule':[],'csv':{'__status__':'STEP_UNAVAILABLE'}})
b=[{'kind':'doi','value':'10.1000/a'},{'kind':'doi','value':'10.1000/b'}];left={'source':'A','query_id':'q','observed_at':'2025-01-01T00:00:00Z','identifiers':b};right={'source':'B','query_id':'q','observed_at':'2025-01-01T00:00:00Z','identifiers':b[1:]}
add('R1','Research bibliography citation coverage and overlap','citation-review',{'bibliography':b,'known':b[:1],'index_left':left,'index_right':right},{'citation_coverage':{'unique_total':2,'unique_resolved':1},'index_overlap':{'intersection':['doi:10.1000/b'],'jaccard':{'numerator':1,'denominator':2}}})
line='f'*64;csv='path,digest,mode\nartifact.txt,'+line+',text\n'
add('H1','Prepare a release checksum report CSV','checksum-report',{'algorithm':'sha256','lines':[line+'  artifact.txt']},{'listing':{'count':1,'bytes_verified':False},'csv':csv,'report_digest':hashlib.sha256(csv.encode()).hexdigest()})
# Unseen paraphrases selected from recipe anchors, plus explicit choice with vague language.
add('C2','CSV data quality profile with frequency counts','csv-profile',{'csv_text':'k,v\nx,1\nx,2\n','group_key':'k'},{'columns':['k','v'],'profile':{'row_count':2},'counts':[{'value':'x','count':2}]})
add('H2','Bundle checksum digest report','checksum-report',{'algorithm':'sha512','lines':[]},{'listing':{'count':0,'bytes_verified':False},'csv':'path,digest,mode\n','report_digest':hashlib.sha256(b'path,digest,mode\n').hexdigest()})
add('X1','Make this useful','csv-profile',{'csv_text':'a\n1\n','group_key':'a'},{'columns':['a'],'profile':{'row_count':1},'counts':[{'value':'1','count':1}]},True)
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
 ('Create staffing coverage plan and inventory replenishment plan with demand',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_AMBIGUOUS'),
 ('Build me something',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_NO_MATCH'),
 ('CSV schema profile group counts or write a novel',{'task_recipe':{'inputs':{}}},'TASK_RECIPE_AMBIGUOUS'),
 ('Profile CSV schema and group counts',{'task_recipe':{'inputs':{'csv_text':'a\n1\n'}}},'TASK_RECIPE_NEEDS_INPUT'),
 ('Profile CSV schema and group counts',{'task_recipe':{'inputs':{'csv_text':3,'group_key':'a','extra':True}}},'TASK_RECIPE_NEEDS_INPUT'),
 ('Profile CSV schema and group counts',{'task_recipe':{'inputs':{'csv_text':'a,a\n1,2\n','group_key':'a'}}},'TASK_RECIPE_PLAN_REFUSED'),
 ('Profile CSV schema and group counts',{'task_recipe':{'inputs':{'csv_text':{'$ref':'x','path':'/a'},'group_key':'a'}}},'TASK_RECIPE_REFUSED'),
 ('Profile CSV schema and group counts',{'task_recipe':{'inputs':{'csv_text':'a\n1\n','group_key':'a','api_key':'inert'}}},'REFUSED'),
 ('Send an email about CSV schema and group counts',{'task_recipe':{'inputs':{}}},'OUT_OF_SCOPE'),
 ('Do not create inventory plan with cost',{'task_recipe':{'inputs':{}}},'AMBIGUOUS'),
 ('route:data.csv_parse',{'task_recipe':{'inputs':{}}},'REFUSED'),
 ('Make this useful',{'task_recipe':{'inputs':{},'recipe_id':'unknown'}},'TASK_RECIPE_NO_MATCH'),
 ('Make this useful',{'task_recipe':{'inputs':{}},'allow_public':True},'REFUSED'),
 ('Make this useful',{'task_recipe':{'inputs':{}},'workflow_intents':[]},'REFUSED')]
negative=[]
for q,o,want in controls:
 p=recommendation(e,q,o);assert p['status']==want,(q,p,want);assert p['attempted'] is False and p.get('steps',[])==[];negative.append([q,o,want,p])
report={'results':results,'controls':negative,'summary':{'recipes':len(set(c['recipe']for c in cases)),'workflows':len(results),'named_outputs':sum(len(x['receipt']['outputs'])for x in results),'available_outputs':sum(y['status']=='AVAILABLE'for x in results for y in x['receipt']['outputs']),'controls':len(negative)}}
print(json.dumps(report,indent=2))
