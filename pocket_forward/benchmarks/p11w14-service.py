import itertools,random,json
from pocket_executor import Executor
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('no network')));rng=random.Random(1401)
G='graph.service_dependency_availability';P='optimize.service_recovery_selection'
def independent(nodes,repaired=()):
 # Relax activation distances one node at a time; OR=min, AND=max.
 n=len(nodes);d=[n+1]*n
 for _ in range(n+1):
  for i,x in enumerate(nodes):
   if not x['available'] and i not in repaired:continue
   best=0 if not x['requirements'] else 1+max(min(d[j]for j in g)for g in x['requirements'])
   d[i]=min(d[i],best)
 active=[i for i,v in enumerate(d)if v<=n];waves=[[i for i,v in enumerate(d)if v==k]for k in range(max([d[i]for i in active],default=-1)+1)]
 return {'active':active,'inactive':[i for i in range(n)if i not in active],'activation_waves':waves,'services':[{'service':i,'available':x['available'] or i in repaired,'active':i in active,'activation_wave':d[i] if i in active else None,'unsatisfied_groups':[k for k,g in enumerate(x['requirements'])if not any(j in active for j in g)]}for i,x in enumerate(nodes)],'scope':'SUPPLIED_DEPENDENCY_MODEL_ONLY'}
def oracle(r,a):
 nodes=a['services'];base=independent(nodes)
 if r==G:return base
 w=a['weights'];rep=a['repairs'];value=lambda x:sum(w[j]for j in x['active']);choices=[]
 for k in range(len(rep)+1):
  for ix in itertools.combinations(range(len(rep)),k):
   cost=sum(rep[i]['cost']for i in ix)
   if cost>a['budget']:continue
   post=independent(nodes,{rep[i]['service']for i in ix});choices.append((-value(post),cost,ix,post))
 v,cost,ix,post=min(choices,key=lambda x:x[:3]);b=value(base)
 return {'baseline_weight':b,'total_weight':-v,'added_weight':-v-b,'total_cost':cost,'remaining_budget':a['budget']-cost,'selected':[{'repair':i,**rep[i]}for i in ix],'newly_active':sorted(set(post['active'])-set(base['active'])),'post_repair':post,'scope':'HYPOTHETICAL_REPAIR_PLAN_ONLY'}
cases=[];examples=json.load(open('galaxy/examples.json'))
def add(r,a):
 want=oracle(r,a);z=e.run(r,a,'execute');assert z['status']=='EXECUTED' and z['result']==want,(r,a,z,want);cases.append({'route':r,'args':a,'expected':want})
for _ in range(100):
 n=rng.randrange(1,9);nodes=[{'available':bool(rng.randrange(2)),'requirements':[[rng.randrange(n) for _ in range(rng.randrange(1,4))]for _ in range(rng.randrange(3))]}for _ in range(n)]
 add(G,{'services':nodes});add(P,{'services':nodes,'weights':[rng.randrange(7)for _ in range(n)],'repairs':[{'service':i,'cost':rng.randrange(5)}for i,x in enumerate(nodes)if not x['available']],'budget':rng.randrange(10)})
for r in [G,P]:add(r,examples[r])
add(G,{'services':[{'available':True,'requirements':[] if i==0 else [[i-1]]}for i in range(24)]})
add(P,{'services':[{'available':False,'requirements':[]}for _ in range(12)],'weights':[1]*12,'repairs':[{'service':i,'cost':1}for i in range(12)],'budget':6})
bad=[]
for r,k,v in [(G,'services',[]),(G,'services',[{'available':1,'requirements':[]}]),(G,'services',[{'available':True,'requirements':[[]]}]),(G,'services',[{'available':True,'requirements':[[2]]}]),(P,'weights',[]),(P,'budget',True),(P,'repairs',[{'service':3,'cost':1}]),(P,'repairs',[{'service':0,'cost':1},{'service':0,'cost':2}])]:
 a={**examples[r],k:v};assert e.run(r,a,'execute')['status']=='REFUSED';bad.append({'route':r,'args':a})
work=[]
for r,path in [(G,'/services'),(P,'/selected')]:
 cols=['service','activation_wave'] if r==G else ['repair','service','cost']
 steps=[{'id':'model','route':r,'arguments':examples[r]},{'id':'table','route':'data.csv_render','arguments':{'rows':{'$ref':'model','path':path},'columns':cols}}]
 c={'outputs':[{'name':'model','step':'model','path':''},{'name':'csv','step':'table','path':'/text'}]}
 w=run_workflow(e,steps,'execute',c);assert w['status']=='WORKFLOW_EXECUTED';assert w['outputs'][0]['value']==oracle(r,examples[r]);work.append({'steps':steps,'controls':c,'outputs':w['outputs']})
print(json.dumps({'cases':cases,'controls':bad,'workflows':work,'summary':{'valid':len(cases),'invalid':len(bad),'workflows':len(work)}},indent=2))
