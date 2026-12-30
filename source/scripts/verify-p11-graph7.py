import random,json,sys,itertools
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError("Unexpected network")));rng=random.Random(1104);cases=[]
def run(route,args):
 p=e.run(route,args,"plan");assert p["status"]=="READY_TO_TEST" and not p["attempted"],p
 r=e.run(route,args,"execute");assert r["status"]=="EXECUTED",r
 cases.append({"route":route,"args":args,"status":"EXECUTED","result":r["result"]});return r["result"]
def refuse(route,args):
 for mode in ("plan","execute"):
  r=e.run(route,args,mode);assert r["status"]=="REFUSED" and not r["attempted"],r
 cases.append({"route":route,"args":args,"status":"REFUSED"})
import math
rng=random.Random(1107)
for _ in range(35):
 n=rng.randint(1,7);edges=[[i,j] for i in range(n) for j in range(n) if rng.random()<.2];r=run('graph.topological_order_count',{'nodes':n,'edges':edges})
 count=sum(all(p.index(i)<p.index(j) for i,j in edges) for p in itertools.permutations(range(n)))
 assert r=={'count':count,'acyclic':count>0}
 n=rng.randint(2,7);s,t=rng.sample(range(n),2);k=rng.randint(1,10);edges=[[i,j,rng.randint(0,7)] for i in range(n) for j in range(n) if i!=j and rng.random()<.4]
 if edges:edges.append(edges[0][:2]+[rng.randint(0,7)])
 costs={}
 for i,j,c in edges:costs[i,j]=min(c,costs.get((i,j),c))
 found=[]
 for l in range(n-1):
  for p in itertools.permutations([i for i in range(n) if i not in (s,t)],l):
   v=(s,*p,t)
   if all((i,j) in costs for i,j in zip(v,v[1:])):found.append((sum(costs[i,j] for i,j in zip(v,v[1:])),list(v)))
 found.sort();r=run('graph.k_shortest_simple_paths',{'nodes':n,'edges':edges,'source':s,'sink':t,'k':k})
 assert r=={'paths':[{'vertices':p,'cost':c} for c,p in found[:k]],'total_simple_paths':len(found)}
 assert run('graph.k_shortest_simple_paths',{'nodes':n,'edges':list(reversed(edges)),'source':s,'sink':t,'k':k})==r
 n=rng.randint(1,7);f=[rng.randint(0,8) for _ in range(n)];r=run('optimize.optimal_bst',{'frequencies':f})
 def bst(order):
  root=order[0];left={};right={};depth={root:1}
  for i in order[1:]:
   k=root
   while True:
    side=left if i<k else right
    if k not in side:side[k]=i;depth[i]=depth[k]+1;break
    k=side[k]
  return sum(f[i]*d for i,d in depth.items())
 assert r['weighted_comparisons']==min(bst(p) for p in itertools.permutations(range(n)))==sum(v*d for v,d in zip(f,r['depth']))
 assert r['parent'][r['root']] is None and all(r['depth'][p]+1==r['depth'][i] for i,p in enumerate(r['parent']) if p is not None)
 jobs=[[rng.randint(1,8),rng.randint(0,8)] for _ in range(rng.randint(1,7))];r=run('optimize.smith_order',{'jobs':jobs})
 def objective(order):
  finish=cost=0
  for i in order:finish+=jobs[i][0];cost+=finish*jobs[i][1]
  return cost
 assert r['weighted_completion']==min(objective(p) for p in itertools.permutations(range(len(jobs))))==objective(r['order'])
 assert r['weighted_completion']==sum(j[1]*r['completion'][i] for i,j in enumerate(jobs))
 n=rng.randint(1,7);m=[[rng.randint(-8,8) for j in range(n)] for i in range(n)];r=run('optimize.bottleneck_assignment',{'costs':m})
 assert r['bottleneck']==min(max(m[i][j] for i,j in enumerate(p)) for p in itertools.permutations(range(n)))
 assert sorted(i for i,j in r['assignment'])==sorted(j for i,j in r['assignment'])==list(range(n))
 assert max(m[i][j] for i,j in r['assignment'])==r['bottleneck']
assert run('graph.topological_order_count',{'nodes':18,'edges':[]})['count']==math.factorial(18)
assert run('graph.topological_order_count',{'nodes':2,'edges':[[0,0]]})['count']==0
n=8;edges=[[i,j,1] for i in range(n) for j in range(n) if i!=j]
assert run('graph.k_shortest_simple_paths',{'nodes':n,'edges':edges,'source':0,'sink':7,'k':20})['total_simple_paths']==sum(math.factorial(6)//math.factorial(6-i) for i in range(7))
assert run('optimize.optimal_bst',{'frequencies':[0]*48})['root']==0
assert run('optimize.smith_order',{'jobs':[[100000,100000]]*256})['weighted_completion']==100000**2*256*257//2
assert run('optimize.bottleneck_assignment',{'costs':[[0 if i==j else 10 for j in range(40)] for i in range(40)]})['bottleneck']==0
for route,a in [
 ('graph.topological_order_count',{'nodes':19,'edges':[]}),('graph.topological_order_count',{'nodes':2,'edges':[[0,True]]}),
 ('graph.k_shortest_simple_paths',{'nodes':9,'edges':[],'source':0,'sink':1,'k':1}),('graph.k_shortest_simple_paths',{'nodes':2,'edges':[[0,1,-1]],'source':0,'sink':1,'k':1}),('graph.k_shortest_simple_paths',{'nodes':2,'edges':[],'source':0,'sink':0,'k':1}),
 ('optimize.optimal_bst',{'frequencies':[]}),('optimize.optimal_bst',{'frequencies':[1]*49}),('optimize.smith_order',{'jobs':[[100001,1]]}),('optimize.smith_order',{'jobs':[[1,1]]*257}),
 ('optimize.bottleneck_assignment',{'costs':[[1,2]]}),('optimize.bottleneck_assignment',{'costs':[[True]]}),('optimize.bottleneck_assignment',{'costs':[[1]],'extra':0})]:refuse(route,a)
(root/'p11-graph7-parity.json').write_text(json.dumps(cases,separators=(',',':')))
print('Independent exact oracle positives',sum(c['status']=='EXECUTED' for c in cases),'negative',sum(c['status']=='REFUSED' for c in cases))
