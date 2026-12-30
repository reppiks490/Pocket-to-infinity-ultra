"""Exhaustive Cartesian oracles independent of the dynamic programs."""
import itertools,random,json,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
from routing import recommendation
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
S='optimize.staffing_pattern_cover';I='optimize.inventory_lot_plan'
def staff_oracle(a):
 d=a['demand'];workers=a['workers'];best=None
 for choices in itertools.product(*(range(len(w)) for w in workers)):
  selected=[w[j] for w,j in zip(workers,choices)];cover=[sum(p['coverage'][i] for p in selected) for i in range(len(d))]
  if any(x<y for x,y in zip(cover,d)):continue
  cost=sum(p['cost'] for p in selected);candidate=(cost,choices,cover)
  if best is None or candidate[:2]<best[:2]:best=candidate
 if best is None:return {'feasible':False,'total_cost':None,'assignments':[],'coverage':[],'scope':'EXACT_SUPPLIED_PATTERN_SET'}
 cost,choices,cover=best
 return {'feasible':True,'total_cost':cost,'assignments':[{'worker':i,'pattern':j,'cost':workers[i][j]['cost']}for i,j in enumerate(choices)],'coverage':cover,'scope':'EXACT_SUPPLIED_PATTERN_SET'}
def inventory_oracle(a):
 best=None;n=len(a['demand'])
 for orders in itertools.product(*(range(x+1) for x in a['order_capacity'])):
  stock=a['initial_stock'];rows=[];cost=0
  for t,q in enumerate(orders):
   end=stock+q-a['demand'][t]
   if end<0 or stock+q>a['max_stock']:break
   uc=q*a['unit_cost'][t];sc=a['setup_cost'][t] if q else 0;hc=end*a['holding_cost'][t];cost+=uc+sc+hc
   rows.append({'period':t,'starting_stock':stock,'order':q,'demand':a['demand'][t],'ending_stock':end,'unit_cost':uc,'setup_cost':sc,'holding_cost':hc});stock=end
  if len(rows)!=n or stock!=a['terminal_stock']:continue
  cand=(cost,orders,rows)
  if best is None or cand[:2]<best[:2]:best=cand
 if best is None:return {'feasible':False,'total_cost':None,'schedule':[],'scope':'DETERMINISTIC_SUPPLIED_INVENTORY'}
 return {'feasible':True,'total_cost':best[0],'schedule':best[2],'scope':'DETERMINISTIC_SUPPLIED_INVENTORY'}
rng=random.Random(11011);matrix=[];neg=[]
for i in range(140):
 m=rng.randint(1,4);n=rng.randint(1,6);a={'demand':[rng.randrange(3) for _ in range(m)],'workers':[[{'coverage':[rng.randrange(2)for _ in range(m)],'cost':rng.randrange(5)}for _ in range(rng.randint(1,4))]for _ in range(n)]}
 matrix.append([S,a,staff_oracle(a)])
for i in range(140):
 n=rng.randint(1,5);cap=rng.randint(0,5);a={'demand':[rng.randrange(6)for _ in range(n)],'initial_stock':rng.randint(0,cap),'max_stock':cap,'terminal_stock':rng.randint(0,cap),'order_capacity':[rng.randrange(5)for _ in range(n)],'unit_cost':[rng.randrange(5)for _ in range(n)],'setup_cost':[rng.randrange(5)for _ in range(n)],'holding_cost':[rng.randrange(5)for _ in range(n)]};matrix.append([I,a,inventory_oracle(a)])
# Closed-form scale/tie cases, not exponential oracles.
a={'demand':[4]*6,'workers':[[{'coverage':[0]*6,'cost':0},{'coverage':[1]*6,'cost':1}]]*12}
# State bound 5^6 exceeds cap: must refuse rather than overstate infeasibility.
neg.append([S,a])
a={'demand':[1]*8,'workers':[[{'coverage':[0]*8,'cost':0},{'coverage':[1]*8,'cost':1}]]*12}
matrix.append([S,a,{'feasible':True,'total_cost':1,'assignments':[{'worker':i,'pattern':int(i==11),'cost':int(i==11)}for i in range(12)],'coverage':[1]*8,'scope':'EXACT_SUPPLIED_PATTERN_SET'}])
a={'demand':[1]*24,'initial_stock':0,'max_stock':100,'terminal_stock':0,'order_capacity':[100]*24,'unit_cost':[1]*24,'setup_cost':[0]*24,'holding_cost':[1]*24}
matrix.append([I,a,{'feasible':True,'total_cost':24,'schedule':[{'period':i,'starting_stock':0,'order':1,'demand':1,'ending_stock':0,'unit_cost':1,'setup_cost':0,'holding_cost':0}for i in range(24)],'scope':'DETERMINISTIC_SUPPLIED_INVENTORY'}])
ex=json.load(open('galaxy/examples.json'));s=ex[S];i=ex[I]
for patch in [{'demand':[]},{'demand':[5,1]},{'workers':[]},{'workers':[[]]},{'workers':[[{'coverage':[1],'cost':1}]]},{'workers':[[{'coverage':[1,2],'cost':1}]]},{'workers':[[{'coverage':[1,1],'cost':-1}]]},{'workers':[[{'coverage':[True,1],'cost':1}]]}]:neg.append([S,{**s,**patch}])
for patch in [{'demand':[]},{'initial_stock':6},{'terminal_stock':6},{'max_stock':-1},{'unit_cost':[1]},{'holding_cost':[0,0,-1]},{'order_capacity':[1,2,101]},{'setup_cost':[0,False,0]}]:neg.append([I,{**i,**patch}])
for route,a,w in matrix:
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED' and r['result']==w,(route,a,r,w)
for route,a in neg:assert e.run(route,a,'execute')['status']=='REFUSED',(route,a)
# Real operational handoffs: select plan, export its exact rows to CSV.
work=[]
for route,args,key,columns in [(S,s,'assignments',['worker','pattern','cost']),(I,i,'schedule',['period','order','demand','ending_stock'])]:
 opts={'workflow_intents':[{'id':'plan','intent':'route:'+route,'arguments':args},{'id':'csv','intent':'route:data.csv_render','arguments':{'rows':{'$ref':'plan','path':'/'+key},'columns':columns}}]}
 plan=recommendation(e,'Prepare operations handoff',opts);assert plan['status']=='INTENT_WORKFLOW_PLANNED',plan
 w=run_workflow(e,plan['steps'],'execute');assert w['status']=='WORKFLOW_EXECUTED'
 want=staff_oracle(args) if route==S else inventory_oracle(args)
 assert w['steps'][0]['receipt']['result']==want
 expected=','.join(columns)+'\n'+''.join(','.join(str(row[c])for c in columns)+'\n'for row in want[key])
 assert w['steps'][1]['receipt']['result']['text']==expected
 work.append({'intents':opts,'steps':plan['steps'],'receipt':w,'expected_csv':expected})
pathlib.Path('p11w11-reference.json').write_text(json.dumps({'matrix':matrix,'negative':neg,'workflows':work},indent=2)+'\n')
pathlib.Path('staffing-handoff.csv').write_text(work[0]['expected_csv']);pathlib.Path('inventory-handoff.csv').write_text(work[1]['expected_csv'])
print(json.dumps({'positive':len(matrix),'exhaustive_small':280,'closed_form_scale':2,'negative':len(neg),'workflows':len(work),'feasible':sum(x[2]['feasible'] for x in matrix)}))
