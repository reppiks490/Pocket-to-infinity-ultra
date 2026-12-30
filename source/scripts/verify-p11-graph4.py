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
for _ in range(60):
 n,m=rng.randint(1,6),rng.randint(1,6);edges=[[i,j] for i in range(n) for j in range(m) if rng.random()<.38]
 r=run("graph.bipartite_cover",{"left":n,"right":m,"edges":edges+edges[:2]})
 # Enumerate all possible vertex covers, not matchings.
 best=min(k for k in range(n+m+1) if any(all(i in subset or n+j in subset for i,j in edges) for subset in map(set,itertools.combinations(range(n+m),k))))
 c=r["minimum_cover"];p=r["matching"]
 assert len(c["left"])+len(c["right"])==best==len(p)==r["size"]
 assert all(i in c["left"] or j in c["right"] for i,j in edges)
 assert all(x in edges for x in p) and len({x[0] for x in p})==len(p)==len({x[1] for x in p})
 n=rng.randint(2,7);s,t=rng.sample(range(n),2);edges=[[i,j,rng.randint(0,20)] for i in range(n) for j in range(n) if i!=j and rng.random()<.38]
 if edges:edges.append(edges[0][:2]+[rng.randint(0,20)])
 r=run("graph.widest_path",{"nodes":n,"edges":edges,"source":s,"sink":t})
 # Enumerate simple paths; parallel edges use strongest capacity.
 cap={}
 for i,j,c in edges:cap[i,j]=max(c,cap.get((i,j),-1))
 vals=[]
 def walk(path,k):
  if path[-1]==t:vals.append(k);return
  for j in range(n):
   if j not in path and (path[-1],j) in cap:walk(path+[j],min(k,cap[path[-1],j]))
 walk([s],1000000)
 assert r["exists"]==bool(vals) and r["capacity"]==(max(vals) if vals else None)
 if vals:
  p=r["path"];assert p[0]==s and p[-1]==t and len(p)==len(set(p))
  assert min(cap[i,j] for i,j in zip(p,p[1:]))==max(vals)
 n=rng.randint(1,10);groups=[[j for j in range(n) if rng.random()<.35] for _ in range(rng.randint(0,10))]
 r=run("optimize.set_cover",{"universe":n,"sets":groups})
 target=set(range(n));best=None
 for k in range(len(groups)+1):
  best=next((list(c) for c in itertools.combinations(range(len(groups)),k) if set().union(*(set(groups[i]) for i in c))==target),None)
  if best is not None:break
 assert r=={"possible":best is not None,"count":len(best) if best is not None else None,"selected":best or []}
 n=rng.randint(1,7);jobs=[[rng.randint(1,8),rng.randint(0,30),rng.randint(0,5)] for _ in range(n)]
 r=run("optimize.tardiness_order",{"jobs":jobs})
 def cost(order):
  t=0;z=0;late=[0]*n
  for i in order:
   p,d,w=jobs[i];t+=p;late[i]=max(0,t-d);z+=late[i]*w
  return z,late
 want=min(cost(p)[0] for p in itertools.permutations(range(n)))
 assert sorted(r["order"])==list(range(n)) and cost(r["order"])==(want,r["tardiness"]) and r["weighted_tardiness"]==want
# Explicit stable ties and large boundaries.
r=run("optimize.set_cover",{"universe":64,"sets":[list(range(32)),list(range(32,64)),list(range(0,64,2)),list(range(1,64,2))]+[[]]*14});assert r["selected"]==[0,1]
r=run("optimize.tardiness_order",{"jobs":[[1,0,1]]*15});assert r["weighted_tardiness"]==120 and r["order"]==list(reversed(range(15)))
r=run("graph.bipartite_cover",{"left":128,"right":128,"edges":[[i,i] for i in range(128)]});assert r["size"]==128
r=run("graph.widest_path",{"nodes":128,"edges":[[i,i+1,1000000-i] for i in range(127)],"source":0,"sink":127});assert r["capacity"]==999874 and len(r["path"])==128
r=run("graph.widest_path",{"nodes":2,"edges":[[0,1,0]],"source":0,"sink":1});assert r=={"exists":True,"capacity":0,"path":[0,1]}
r=run("optimize.set_cover",{"universe":19,"sets":[[i] for i in range(18)]});assert r=={"possible":False,"count":None,"selected":[]}
edges=[[i,j] for i in range(32) for j in range(32)]
r=run("graph.bipartite_cover",{"left":32,"right":32,"edges":edges});assert r["size"]==32
assert run("graph.bipartite_cover",{"left":32,"right":32,"edges":list(reversed(edges))})==r
edges=[[0,1,5],[0,2,5],[1,3,4],[2,3,4]]
r=run("graph.widest_path",{"nodes":4,"edges":edges,"source":0,"sink":3});assert r["path"]==[0,1,3]
assert run("graph.widest_path",{"nodes":4,"edges":list(reversed(edges)),"source":0,"sink":3})==r
for route,args in [
 ("graph.bipartite_cover",{"left":129,"right":2,"edges":[]}),
 ("graph.bipartite_cover",{"left":2,"right":2,"edges":[[0,2]]}),
 ("graph.bipartite_cover",{"left":True,"right":2,"edges":[]}),
 ("graph.widest_path",{"nodes":2,"edges":[[0,1,-1]],"source":0,"sink":1}),
 ("graph.widest_path",{"nodes":2,"edges":[],"source":0,"sink":0}),
 ("graph.widest_path",{"nodes":2,"edges":[[0,1,True]],"source":0,"sink":1}),
 ("optimize.set_cover",{"universe":65,"sets":[]}),
 ("optimize.set_cover",{"universe":2,"sets":[[]]*19}),
 ("optimize.set_cover",{"universe":2,"sets":[[2]]}),
 ("optimize.tardiness_order",{"jobs":[]}),
 ("optimize.tardiness_order",{"jobs":[[1,1,1]]*16}),
 ("optimize.tardiness_order",{"jobs":[[0,1,1]]}),
 ("optimize.tardiness_order",{"jobs":[[1,1,1]],"extra":1})]:refuse(route,args)
(root/'p11-graph4-parity.json').write_text(json.dumps(cases,separators=(',',':')))
print("Independent exact oracle positives",sum(c["status"]=="EXECUTED" for c in cases),"negative",sum(c["status"]=="REFUSED" for c in cases))
