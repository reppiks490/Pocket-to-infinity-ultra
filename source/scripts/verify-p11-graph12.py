"""Independent exhaustive option tuples and all contiguous cut sets."""
import itertools,random,json,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'execution-bridge'))
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
W='optimize.workstream_option_plan';B='optimize.ordered_batch_plan'
def work_oracle(a):
 caps=a['capacities'];groups=a['groups'];best=None
 for ids in itertools.product(*(range(len(g))for g in groups)):
  opts=[g[j]for g,j in zip(groups,ids)];used=[sum(r['usage'][i]for r in opts)for i in range(len(caps))]
  if any(x>y for x,y in zip(used,caps)):continue
  value=sum(r['benefit']for r in opts);candidate=(-value,ids,used)
  if best is None or candidate[:2]<best[:2]:best=candidate
 if best is None:return {'feasible':False,'total_benefit':None,'selection':[],'used_resources':[],'remaining_resources':[],'scope':'EXACT_SUPPLIED_OPTION_SET'}
 value,ids,used=best
 return {'feasible':True,'total_benefit':-value,'selection':[{'workstream':i,'option':j,'benefit':groups[i][j]['benefit']}for i,j in enumerate(ids)],'used_resources':used,'remaining_resources':[x-y for x,y in zip(caps,used)],'scope':'EXACT_SUPPLIED_OPTION_SET'}
def batch_oracle(a):
 items=a['items'];n=len(items);best=None
 for mask in range(1<<(n-1)):
  ends=tuple(i+1 for i in range(n-1)if mask&(1<<i))+(n,);rows=[];start=0;total=0
  for end in ends:
   group=items[start:end];dispatch=max(r['ready']for r in group);weight=sum(r['weight']for r in group)
   if weight>a['capacity'] or any(r['due']<dispatch for r in group):break
   wait=sum((dispatch-r['ready'])*r['wait_cost']for r in group);price=a['setup_cost']+wait;total+=price
   rows.append({'start_index':start,'end_exclusive':end,'dispatch_time':dispatch,'total_weight':weight,'setup_cost':a['setup_cost'],'waiting_cost':wait,'batch_cost':price});start=end
  if start<n:continue
  cand=(total,len(ends),ends,rows)
  if best is None or cand[:3]<best[:3]:best=cand
 if best is None:return {'feasible':False,'total_cost':None,'batches':[],'scope':'ORDERED_SUPPLIED_ITEM_PLAN'}
 return {'feasible':True,'total_cost':best[0],'batches':best[3],'scope':'ORDERED_SUPPLIED_ITEM_PLAN'}
rng=random.Random(12012);matrix=[];neg=[]
for _ in range(150):
 m=rng.randint(1,3);n=rng.randint(1,6);a={'capacities':[rng.randrange(8)for _ in range(m)],'groups':[[{'usage':[rng.randrange(5)for _ in range(m)],'benefit':rng.randrange(8)}for _ in range(rng.randint(1,4))]for _ in range(n)]};matrix.append([W,a,work_oracle(a)])
for _ in range(150):
 n=rng.randint(1,9);ready=sorted(rng.randrange(8)for _ in range(n));a={'items':[{'weight':rng.randint(1,4),'ready':t,'due':t+rng.randrange(5),'wait_cost':rng.randrange(5)}for t in ready],'capacity':rng.randint(1,10),'setup_cost':rng.randrange(8)};matrix.append([B,a,batch_oracle(a)])
# Scale/ties with independent closed form.
a={'capacities':[20,20],'groups':[[{'usage':[0,0],'benefit':0},{'usage':[1,1],'benefit':1}]]*20}
matrix.append([W,a,{'feasible':True,'total_benefit':20,'selection':[{'workstream':i,'option':1,'benefit':1}for i in range(20)],'used_resources':[20,20],'remaining_resources':[0,0],'scope':'EXACT_SUPPLIED_OPTION_SET'}])
a={'items':[{'weight':1,'ready':0,'due':0,'wait_cost':1}]*200,'capacity':10,'setup_cost':1}
matrix.append([B,a,{'feasible':True,'total_cost':20,'batches':[{'start_index':i,'end_exclusive':i+10,'dispatch_time':0,'total_weight':10,'setup_cost':1,'waiting_cost':0,'batch_cost':1}for i in range(0,200,10)],'scope':'ORDERED_SUPPLIED_ITEM_PLAN'}])
ex=json.load(open('galaxy/examples.json'));w=ex[W];b=ex[B]
for patch in [{'capacities':[]},{'capacities':[100,100,100]},{'groups':[]},{'groups':[[]]},{'groups':[[{'usage':[1],'benefit':1}]]},{'groups':[[{'usage':[1,2],'benefit':-1}]]},{'groups':[[{'usage':[True,0],'benefit':1}]]},{'groups':[[{'usage':[101,0],'benefit':1}]]}]:neg.append([W,{**w,**patch}])
for patch in [{'items':[]},{'capacity':0},{'setup_cost':-1},{'items':[{'weight':0,'ready':1,'due':2,'wait_cost':1}]},{'items':[{'weight':1,'ready':3,'due':2,'wait_cost':1}]},{'items':[{'weight':1,'ready':3,'due':4,'wait_cost':1},{'weight':1,'ready':2,'due':4,'wait_cost':1}]},{'items':[{'weight':1,'ready':0,'due':2,'wait_cost':True}]},{'items':[{'weight':1,'ready':0,'due':1,'wait_cost':0}]*201}]:neg.append([B,{**b,**patch}])
for route,a,want in matrix:
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED' and r['result']==want,(route,a,r,want)
for route,a in neg:assert e.run(route,a,'execute')['status']=='REFUSED',(route,a)
work=[]
for route,args,key,columns,summary in [(W,w,'selection',['workstream','option','benefit'],'total_benefit'),(B,b,'batches',['start_index','end_exclusive','dispatch_time','total_weight','batch_cost'],'total_cost')]:
 opts={'workflow_intents':[{'id':'plan','intent':'route:'+route,'arguments':args},{'id':'csv','intent':'route:data.csv_render','arguments':{'rows':{'$ref':'plan','path':'/'+key},'columns':columns}}]}
 plan=recommendation(e,'Build planning handoff',opts);assert plan['status']=='INTENT_WORKFLOW_PLANNED',plan
 controls={'outputs':[{'name':'objective','step':'plan','path':'/'+summary},{'name':'csv','step':'csv','path':'/text'}]}
 result=run_workflow(e,plan['steps'],'execute',controls);assert result['status']=='WORKFLOW_EXECUTED'
 want=work_oracle(args) if route==W else batch_oracle(args);assert result['steps'][0]['receipt']['result']==want
 expected=','.join(columns)+'\n'+''.join(','.join(str(row[c])for c in columns)+'\n'for row in want[key])
 assert result['outputs'][0]['value']==want[summary] and result['outputs'][1]['value']==expected
 work.append({'intents':opts,'steps':plan['steps'],'controls':controls,'receipt':result,'expected_csv':expected})
pathlib.Path('p11w12-reference.json').write_text(json.dumps({'matrix':matrix,'negative':neg,'workflows':work},indent=2)+'\n')
pathlib.Path('workstream-handoff.csv').write_text(work[0]['expected_csv']);pathlib.Path('batch-handoff.csv').write_text(work[1]['expected_csv'])
print(json.dumps({'positive':len(matrix),'exhaustive_small':300,'closed_form_scale':2,'negative':len(neg),'workflows':len(work),'feasible':sum(x[2]['feasible'] for x in matrix)}))
