import itertools,random,json
from pocket_executor import Executor
from workflow import run_workflow
rng=random.Random(1327);e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError("no network")))
T='optimize.budgeted_test_selection';P='optimize.dependency_closed_selection'
def subsets(n):
 for k in range(n+1):yield from itertools.combinations(range(n),k)
def oracle(r,a):
 if r==T:
  arr=a['tests'];w=a['requirement_weights'];valid=[]
  for s in subsets(len(arr)):
   cost=sum(arr[i]['duration'] for i in s)
   if cost>a['budget']:continue
   cov=set(j for i in s for j in arr[i]['covers']);valid.append((-sum(w[j] for j in cov),cost,s,cov))
  b,cost,s,cov=min(valid,key=lambda x:x[:3])
  return {'total_weight':-b,'total_duration':cost,'remaining_duration':a['budget']-cost,'covered_requirements':sorted(cov),'uncovered_requirements':sorted(set(range(len(w)))-cov),'selection':[{'test':i,'duration':arr[i]['duration']} for i in s],'scope':'DECLARED_COVERAGE_NOT_TEST_EXECUTION'}
 arr=a['projects'];valid=[]
 for s in subsets(len(arr)):
  cost=sum(arr[i]['cost'] for i in s)
  if cost>a['budget'] or any(i in s and j not in s for i,j in a['prerequisites']):continue
  valid.append((-sum(arr[i]['benefit']for i in s),cost,s))
 b,cost,s=min(valid)
 return {'total_benefit':-b,'total_cost':cost,'remaining_budget':a['budget']-cost,'selection':[{'project':i,**arr[i]} for i in s],'scope':'DECLARED_PROJECTS_AND_PREREQUISITES_ONLY'}
cases=[]
examples=json.load(open('galaxy/examples.json'))
def add(r,a):
 expected=oracle(r,a);z=e.run(r,a,'execute');assert z['status']=='EXECUTED' and z['result']==expected,(r,a,z,expected);cases.append({'route':r,'args':a,'expected':expected})
for _ in range(150):
 n=rng.randrange(1,9);m=rng.randrange(1,9);add(T,{'requirement_weights':[rng.randrange(7) for _ in range(m)],'tests':[{'duration':rng.randrange(7),'covers':[rng.randrange(m) for _ in range(rng.randrange(m+1))]} for _ in range(n)],'budget':rng.randrange(14)})
 add(P,{'projects':[{'cost':rng.randrange(7),'benefit':rng.randrange(10)}for _ in range(n)],'prerequisites':[[i,j] for i in range(n) for j in range(n) if rng.random()<.16],'budget':rng.randrange(14)})
for r in [T,P]:add(r,examples[r])
add(T,{'requirement_weights':[1]*16,'tests':[{'duration':1,'covers':[i]} for i in range(16)],'budget':8})
add(P,{'projects':[{'cost':1,'benefit':1}for _ in range(16)],'prerequisites':[[i,i-1] for i in range(1,16)],'budget':8})
controls=[]
for r,k,v in [(T,'requirement_weights',[]),(T,'budget',True),(T,'tests',[{'duration':1,'covers':[99]}]),(T,'tests',[{'duration':-1,'covers':[]}]),(P,'projects',[]),(P,'prerequisites',[[0,99]]),(P,'budget',-1),(P,'projects',[{'cost':1,'benefit':1,'extra':1}])]:
 a={**examples[r],k:v};z=e.run(r,a,'execute');assert z['status']=='REFUSED';controls.append({'route':r,'args':a})
work=[]
for r,cols,objective,expected_csv in [(T,['test','duration'],'total_weight','test,duration\n0,2\n2,1\n'),(P,['project','cost','benefit'],'total_benefit','project,cost,benefit\n0,2,1\n1,2,8\n')]:
 steps=[{'id':'plan','route':r,'arguments':examples[r]},{'id':'table','route':'data.csv_render','arguments':{'rows':{'$ref':'plan','path':'/selection'},'columns':cols}}]
 controls2={'outputs':[{'name':'objective','step':'plan','path':'/'+objective},{'name':'csv','step':'table','path':'/text'}]}
 w=run_workflow(e,steps,'execute',controls2);assert w['status']=='WORKFLOW_EXECUTED' and w['outputs'][1]['value']==expected_csv,(r,w)
 work.append({'steps':steps,'controls':controls2,'outputs':w['outputs']})
print(json.dumps({'cases':cases,'controls':controls,'workflows':work,'summary':{'valid':len(cases),'invalid':len(controls),'workflows':len(work)}},indent=2))
