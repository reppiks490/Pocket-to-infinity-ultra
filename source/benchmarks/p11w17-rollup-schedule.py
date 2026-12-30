import itertools,random,json
from pocket_executor import Executor
from workflow import run_workflow
rng=random.Random(1705);e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('no network')));G='graph.tree_subtree_rollup';P='optimize.precedence_weighted_completion'
def tree_oracle(a):
 p=a['parents'];w=a['weights'];n=len(p);root=p.index(-1)
 def chain(i):
  out=[]
  while i!=-1:out.append(i);i=p[i]
  return out
 paths=[chain(i)for i in range(n)];leaf={i for i in range(n)if i not in p};rows=[]
 for i in range(n):
  descendants=[j for j,c in enumerate(paths)if i in c]
  rows.append({'node':i,'parent':p[i] if p[i]>=0 else None,'depth':len(paths[i])-1,'own_weight':w[i],'subtree_weight':sum(w[j]for j in descendants),'subtree_count':len(descendants),'subtree_leaves':len(set(descendants)&leaf),'root_path_weight':sum(w[j]for j in paths[i])})
 return {'root':root,'total_weight':sum(w),'leaf_count':len(leaf),'rows':rows,'scope':'SUPPLIED_HIERARCHY_ONLY'}
def for_order(a,order):
 t=0;out=[]
 for j in order:
  d=a['jobs'][j]['duration'];w=a['jobs'][j]['weight'];out.append({'job':j,'start':t,'finish':t+d,'weight':w,'weighted_completion':w*(t+d)});t+=d
 return sum(x['weighted_completion']for x in out),out
def schedule_oracle(a):
 best=None
 for order in itertools.permutations(range(len(a['jobs']))):
  if any(order.index(i)>=order.index(j)for i,j in a['precedence']):continue
  cost,out=for_order(a,order);candidate=(cost,order,out)
  if best is None or candidate<best:best=candidate
 if best is None:return {'feasible':False,'total_weighted_completion':None,'order':[],'schedule':[],'scope':'SUPPLIED_PRECEDENCE_ONLY'}
 c,o,r=best;return {'feasible':True,'total_weighted_completion':c,'order':list(o),'schedule':r,'scope':'SUPPLIED_PRECEDENCE_ONLY'}
cases=[];examples=json.load(open('galaxy/examples.json'))
def add(r,a,want=None):
 if want is None:want=(tree_oracle if r==G else schedule_oracle)(a)
 z=e.run(r,a,'execute');assert z['status']=='EXECUTED' and z['result']==want,(r,a,z,want);cases.append({'route':r,'args':a,'expected':want})
for _ in range(120):
 n=rng.randrange(1,25);order=list(range(n));rng.shuffle(order);p=[-1]*n
 for i in range(1,n):p[order[i]]=order[rng.randrange(i)]
 add(G,{'parents':p,'weights':[rng.randrange(10)for _ in range(n)]})
 n=rng.randrange(1,8);edges=[[i,j]for i in range(n)for j in range(n)if rng.random()<.13]
 add(P,{'jobs':[{'duration':rng.randrange(1,6),'weight':rng.randrange(6)}for _ in range(n)],'precedence':edges})
for r in [G,P]:add(r,examples[r])
add(G,{'parents':[-1]+list(range(127)),'weights':[1]*128})
a={'jobs':[{'duration':1,'weight':1}for _ in range(16)],'precedence':[]};order=list(range(16));cost,rows=for_order(a,order)
add(P,a,{'feasible':True,'total_weighted_completion':136,'order':order,'schedule':rows,'scope':'SUPPLIED_PRECEDENCE_ONLY'})
bad=[]
for r,k,v in [(G,'parents',[]),(G,'parents',[-1,-1,0,1,1]),(G,'parents',[-1,2,1,0,3]),(G,'weights',[1]),(G,'weights',[1,1,1,1,True]),(P,'jobs',[]),(P,'jobs',[{'duration':0,'weight':1}]),(P,'precedence',[[0,99]]),(P,'jobs',[{'duration':1,'weight':-1}])]:
 a={**examples[r],k:v};assert e.run(r,a,'execute')['status']=='REFUSED';bad.append({'route':r,'args':a})
work=[]
for r,path,cols,csv in [(G,'/rows',['node','subtree_weight','subtree_count'],'node,subtree_weight,subtree_count\n0,20,5\n1,6,3\n2,4,1\n3,2,1\n4,1,1\n'),(P,'/schedule',['job','start','finish','weighted_completion'],'job,start,finish,weighted_completion\n0,0,2,4\n1,2,3,30\n2,3,6,6\n')]:
 steps=[{'id':'plan','route':r,'arguments':examples[r]},{'id':'table','route':'data.csv_render','arguments':{'rows':{'$ref':'plan','path':path},'columns':cols}}]
 c={'outputs':[{'name':'plan','step':'plan','path':''},{'name':'csv','step':'table','path':'/text'}]}
 w=run_workflow(e,steps,'execute',c);assert w['status']=='WORKFLOW_EXECUTED' and w['outputs'][1]['value']==csv,(r,w);work.append({'steps':steps,'controls':c,'outputs':w['outputs']})
print(json.dumps({'cases':cases,'controls':bad,'workflows':work,'summary':{'valid':len(cases),'invalid':len(bad),'workflows':len(work)}},indent=2))
