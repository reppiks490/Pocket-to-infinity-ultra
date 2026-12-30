import json,copy
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('no network')))
d=json.load(open('galaxy/examples.json'));cases=[]
def run(rid,broken,fixed,status,issue,output,expected):
 q='Prepare a report';opt=lambda inp:{'task_recipe':{'recipe_id':rid,'inputs':inp}}
 p=recommendation(e,q,opt(broken));assert p['status']==status and p['attempted'] is False and p['steps']==[] and p['controls'] is None,p
 assert p['plan']['validation']=='INPUT_REPAIR_ADVISORY_ONLY' and not p['plan']['authoritative'] and p['plan']['input_bindings']
 if issue:assert issue in [x for c in p['plan']['step_checks'] for x in c['review_issues']],p
 # The fixed data must be explicitly provided, plan then separately execute.
 good=recommendation(e,q,opt(fixed));assert good['status']=='TASK_RECIPE_PLANNED' and good['attempted'] is False
 w=run_workflow(e,good['steps'],'execute',good['controls']);assert w['status']=='WORKFLOW_EXECUTED'
 assert next(x['value'] for x in w['outputs'] if x['name']==output)==expected,w
 cases.append({'q':q,'broken':opt(broken),'plan':p,'fixed':opt(fixed),'good':good,'outputs':w['outputs']})
inv=d['optimize.inventory_lot_plan'];inv={'demand':[1,1,1],'initial_stock':0,'max_stock':3,'terminal_stock':0,'order_capacity':[3,3,3],'unit_cost':[1,2,3],'setup_cost':[1,1,1],'holding_cost':[0,0,0]}
run('inventory-report',{}, {'inventory':inv},'TASK_RECIPE_NEEDS_INPUT',None,'cost',4)
run('workstream-portfolio-report',{'portfolio':{'capacities':[2]}},{'portfolio':d['optimize.workstream_option_plan']},'TASK_RECIPE_PLAN_REFUSED',{'path':'/groups','rule':'required'},'total_benefit',9)
bad=copy.deepcopy(d['optimize.ordered_batch_plan']);bad['items'][0]['weight']=0
run('ordered-batch-report',{'batch_problem':bad},{'batch_problem':d['optimize.ordered_batch_plan']},'TASK_RECIPE_PLAN_REFUSED',{'path':'/items/0/weight','rule':'minimum'},'total_cost',12)
run('document-version-review',{'before':'a'},{'before':'a','after':'ab'},'TASK_RECIPE_NEEDS_INPUT',None,'edit_distance',{'distance':1})
run('csv-profile',{'csv_text':'a,a\n1,2\n','group_key':'a'},{'csv_text':'a\n1\n1\n','group_key':'a'},'TASK_RECIPE_PLAN_REFUSED',None,'counts',[{'value':'1','count':2}])
run('checksum-report',{'algorithm':'sha256','lines':[],'extra':True},{'algorithm':'sha256','lines':[]},'TASK_RECIPE_NEEDS_INPUT',None,'csv','path,digest,mode\n')
controls=[]
for q,o,status in [('Send an email',{'task_recipe':{'recipe_id':'inventory-report','inputs':{}}},'OUT_OF_SCOPE'),('Prepare report',{'task_recipe':{'recipe_id':'inventory-report','inputs':{'api_key':'SENTINEL'}}},'REFUSED'),('Prepare report',{'task_recipe':{'recipe_id':'inventory-report','inputs':{'inventory':{'$ref':'x','path':''}}}},'TASK_RECIPE_REFUSED')]:
 r=recommendation(e,q,o);assert r['status']==status and r['plan'] is None and r['steps']==[] and 'SENTINEL' not in json.dumps(r);controls.append([q,o,r])
print(json.dumps({'cases':cases,'controls':controls},indent=2))
