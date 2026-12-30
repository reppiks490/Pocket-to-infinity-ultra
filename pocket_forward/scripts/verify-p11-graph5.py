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
from functools import lru_cache
rng=random.Random(1105)
def permutations(n):return itertools.permutations(range(n))
for _ in range(45):
 n=rng.randint(1,7);label=list(range(n));rng.shuffle(label);edges=[[label[i],label[j]] for i in range(n) for j in range(i+1,n) if rng.random()<.4];es=set(map(tuple,edges))
 a={"nodes":n,"edges":edges+edges[:2]};r=run("graph.dag_path_cover",a)
 # any cover can be represented by a permutation and break points where edge missing
 best=min(1+sum((i,j) not in es for i,j in zip(p,p[1:])) for p in permutations(n))
 assert r["count"]==best==n-r["matching_size"]
 assert sorted(sum(r["paths"],[]))==list(range(n))
 assert all((i,j) in es for p in r["paths"] for i,j in zip(p,p[1:]))
 assert run("graph.dag_path_cover",dict(a,edges=list(reversed(edges))))==r
 n=rng.randint(1,10);edges=[[i,j] for i in range(n) for j in range(i+1,n) if rng.random()<.4]
 r=run("graph.maximum_independent_set",{"nodes":n,"edges":edges})
 best=next(list(p) for k in range(n,-1,-1) for p in itertools.combinations(range(n),k) if all(i not in p or j not in p for i,j in edges))
 assert r=={"vertices":best,"size":len(best)}
 d=[rng.randint(1,20) for j in range(rng.randint(2,8))]
 r=run("optimize.matrix_chain",{"dimensions":d})
 # Exhaustive parenthesization by recursive partitions of an immutable chain; no DP table.
 def costs(i,j):
  if i==j:return [0]
  return [a+b+d[i]*d[k+1]*d[j+1] for k in range(i,j) for a in costs(i,k) for b in costs(k+1,j)]
 assert r["scalar_multiplications"]==min(costs(0,len(d)-2))
 jobs=[[rng.randint(0,12),rng.randint(0,12)] for j in range(rng.randint(1,7))]
 r=run("optimize.johnson_flowshop",{"jobs":jobs})
 def makespan(order):
  return max(sum(jobs[i][0] for i in order[:k+1])+sum(jobs[i][1] for i in order[k:]) for k in range(len(order)))
 assert r["makespan"]==makespan(r["order"])==min(makespan(p) for p in permutations(len(jobs)))
 for i,s1,f1,s2,f2 in r["schedule"]:assert f1-s1==jobs[i][0] and f2-s2==jobs[i][1] and s2>=f1
assert run("graph.dag_path_cover",{"nodes":128,"edges":[[i,i+1] for i in range(127)]})["count"]==1
assert run("graph.maximum_independent_set",{"nodes":22,"edges":[]})["size"]==22
assert run("graph.maximum_independent_set",{"nodes":22,"edges":[[i,j] for i in range(22) for j in range(i+1,22)]})["vertices"]==[0]
assert run("optimize.matrix_chain",{"dimensions":[10000]*129})["scalar_multiplications"]==127*10**12
assert run("optimize.johnson_flowshop",{"jobs":[[1000000,1000000]]*256})["makespan"]==257000000
for route,a in [
 ("graph.dag_path_cover",{"nodes":129,"edges":[]}),("graph.dag_path_cover",{"nodes":2,"edges":[[0,1],[1,0]]}),("graph.dag_path_cover",{"nodes":2,"edges":[[0,True]]}),
 ("graph.maximum_independent_set",{"nodes":23,"edges":[]}),("graph.maximum_independent_set",{"nodes":2,"edges":[[0,0]]}),("graph.maximum_independent_set",{"nodes":2,"edges":[[0,2]]}),
 ("optimize.matrix_chain",{"dimensions":[1]}),("optimize.matrix_chain",{"dimensions":[1,10001]}),("optimize.matrix_chain",{"dimensions":[2,True]}),
 ("optimize.johnson_flowshop",{"jobs":[]}),("optimize.johnson_flowshop",{"jobs":[[0,0]]*257}),("optimize.johnson_flowshop",{"jobs":[[1,-1]]}),("optimize.johnson_flowshop",{"jobs":[[1,2]],"extra":0})]:refuse(route,a)
(root/'p11-graph5-parity.json').write_text(json.dumps(cases,separators=(',',':')))
print("Independent exact oracle positives",sum(c["status"]=="EXECUTED" for c in cases),"negative",sum(c["status"]=="REFUSED" for c in cases))
