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
rng=random.Random(1106)
def flow_oracle(n,edges,s,t,quantity):
 best=(-1,None)
 for f in itertools.product(*(range(x[2]+1) for x in edges)):
  bal=[0]*n
  for (i,j,cap,c),v in zip(edges,f):bal[i]-=v;bal[j]+=v
  if any(bal[i] for i in range(n) if i not in (s,t)) or bal[t]!=-bal[s] or not 0<=bal[t]<=quantity:continue
  cost=sum(x[3]*v for x,v in zip(edges,f))
  if bal[t]>best[0] or bal[t]==best[0] and cost<best[1]:best=(bal[t],cost)
 return best
for _ in range(45):
 n=rng.randint(1,9);edges=[[i,j] for i in range(n) for j in range(n) if rng.random()<.18];r=run('graph.transitive_closure',{'nodes':n,'edges':edges})
 # Boolean matrix powers 1..n (independent from BFS).
 m=[[int([i,j] in edges) for j in range(n)] for i in range(n)];power=[r[:] for r in m];union=[r[:] for r in m]
 for k in range(2,n+1):
  power=[[int(any(power[i][u] and m[u][j] for u in range(n))) for j in range(n)] for i in range(n)]
  union=[[union[i][j] or power[i][j] for j in range(n)] for i in range(n)]
 assert r['reachable']==[[j for j,v in enumerate(row) if v] for row in union]
 n=rng.randint(2,5);s,t=rng.sample(range(n),2);edges=[[i,j,rng.randint(0,2),rng.randint(0,5)] for i,j in rng.sample([(i,j) for i in range(n) for j in range(n) if i!=j],min(n*(n-1),7))];target=rng.randint(0,4)
 a={'nodes':n,'edges':edges,'source':s,'sink':t,'quantity':target};r=run('graph.minimum_cost_flow',a)
 assert (r['delivered'],r['cost'])==flow_oracle(n,edges,s,t,target) and r['complete']==(r['delivered']==target)
 bal=[0]*n
 for (i,j,cap,c),v in zip(edges,r['edge_flows']):assert 0<=v<=cap;bal[i]-=v;bal[j]+=v
 assert bal[s]==-r['delivered'] and bal[t]==r['delivered'] and all(bal[i]==0 for i in range(n) if i not in (s,t))
 assert sum(v*x[3] for v,x in zip(r['edge_flows'],edges))==r['cost']
 n=rng.randint(1,7);edges=[[i,j] for i in range(n) for j in range(i+1,n) if rng.random()<.4]
 r=run('graph.exact_coloring',{'nodes':n,'edges':edges})
 k=next(k for k in range(1,n+1) if any(all(c[i]!=c[j] for i,j in edges) for c in itertools.product(range(k),repeat=n)))
 assert r['chromatic_number']==k and len(set(r['colors']))==k and all(r['colors'][i]!=r['colors'][j] for i,j in edges)
 assert run('graph.exact_coloring',{'nodes':n,'edges':list(reversed(edges))})==r
 cap=rng.randint(3,10);items=[rng.randint(1,cap) for _ in range(rng.randint(1,7))];r=run('optimize.bin_packing_exact',{'capacity':cap,'items':items})
 # Independent subset partition recursion; first uncovered item must be in one valid complete bin.
 def partitions(mask):
  if mask==0:return 0
  first=mask&-mask;sub=mask;best=len(items)
  while sub:
   if sub&first and sum(items[i] for i in range(len(items)) if sub&(1<<i))<=cap:best=min(best,1+partitions(mask^sub))
   sub=(sub-1)&mask
  return best
 assert r['count']==partitions((1<<len(items))-1)
 assert sorted(sum(r['bins'],[]))==list(range(len(items))) and r['loads']==[sum(items[i] for i in b) for b in r['bins']] and max(r['loads'])<=cap
 n=rng.randint(1,8);sets=[sorted(rng.sample(range(n),rng.randint(1,n))) for _ in range(rng.randint(0,8))];r=run('optimize.exact_cover',{'universe':n,'sets':sets})
 valid=next((list(c) for k in range(len(sets)+1) for c in itertools.combinations(range(len(sets)),k) if sorted(sum([sets[i] for i in c],[]))==list(range(n))),None)
 assert r=={'possible':valid is not None,'count':len(valid) if valid is not None else None,'selected':valid or []}
# Residual reversal necessary: greedy first path 0-1-3-5 consumes cheap assignment and must reroute.
edges=[[0,1,1,0],[0,2,1,0],[1,3,1,0],[1,4,1,1],[2,3,1,1],[2,4,1,100],[3,5,1,0],[4,5,1,0]]
r=run('graph.minimum_cost_flow',{'nodes':6,'edges':edges,'source':0,'sink':5,'quantity':2});assert r['cost']==2 and r['delivered']==2
assert run('graph.transitive_closure',{'nodes':128,'edges':[[i,(i+1)%128] for i in range(128)]})['reachable']==[list(range(128))]*128
assert run('graph.minimum_cost_flow',{'nodes':24,'edges':[[i,i+1,64,1000000] for i in range(23)],'source':0,'sink':23,'quantity':64})['cost']==23*64*1000000
assert run('graph.exact_coloring',{'nodes':14,'edges':[[i,j] for i in range(14) for j in range(i+1,14)]})['chromatic_number']==14
assert run('optimize.bin_packing_exact',{'capacity':100,'items':[51]*14})['count']==14
assert run('optimize.exact_cover',{'universe':64,'sets':[list(range(i,i+4)) for i in range(0,64,4)]})['count']==16
for route,a in [
 ('graph.transitive_closure',{'nodes':129,'edges':[]}),('graph.transitive_closure',{'nodes':2,'edges':[[True,1]]}),
 ('graph.minimum_cost_flow',{'nodes':2,'edges':[[0,1,1,-1]],'source':0,'sink':1,'quantity':1}),('graph.minimum_cost_flow',{'nodes':2,'edges':[],'source':0,'sink':0,'quantity':0}),('graph.minimum_cost_flow',{'nodes':2,'edges':[],'source':0,'sink':1,'quantity':65}),
 ('graph.exact_coloring',{'nodes':15,'edges':[]}),('graph.exact_coloring',{'nodes':2,'edges':[[0,0]]}),('optimize.bin_packing_exact',{'capacity':1,'items':[2]}),('optimize.bin_packing_exact',{'capacity':1,'items':[1]*15}),
 ('optimize.exact_cover',{'universe':65,'sets':[]}),('optimize.exact_cover',{'universe':2,'sets':[[]]}),('optimize.exact_cover',{'universe':2,'sets':[[1]],'extra':0})]:refuse(route,a)
(root/'p11-graph6-parity.json').write_text(json.dumps(cases,separators=(',',':')))
print('Independent exact oracle positives',sum(c['status']=='EXECUTED' for c in cases),'negative',sum(c['status']=='REFUSED' for c in cases))
