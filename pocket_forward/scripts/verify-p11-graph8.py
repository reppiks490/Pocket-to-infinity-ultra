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
rng=random.Random(1108)
for _ in range(40):
 n=rng.randint(1,7);edges=[[i,j] for i in range(n) for j in range(n) if rng.random()<.2];es=set(map(tuple,edges));cycles=[]
 for k in range(1,n+1):
  for p in itertools.permutations(range(n),k):
   if p[0]==min(p) and all((i,j) in es for i,j in zip(p,p[1:]+p[:1])):cycles.append(list(p))
  if cycles:break
 r=run('graph.shortest_directed_cycle',{'nodes':n,'edges':edges});best=min(cycles) if cycles else None
 assert r=={'exists':best is not None,'length':len(best) if best else None,'cycle':best+[best[0]] if best else []}
 assert run('graph.shortest_directed_cycle',{'nodes':n,'edges':list(reversed(edges))})==r
 def acyclic(rem):
  left=[i for i in range(n) if i not in rem]
  reach={(i,j):int((i,j) in es) for i in left for j in left}
  for k in left:
   for i in left:
    for j in left:reach[i,j]|=reach[i,k]&reach[k,j]
  return all(not reach[i,i] for i in left)
 best=next(list(p) for k in range(n+1) for p in itertools.combinations(range(n),k) if acyclic(p))
 r=run('graph.feedback_vertex_set',{'nodes':n,'edges':edges})
 assert r['removed']==best and r['size']==len(best) and sorted(r['topological_order'])==[i for i in range(n) if i not in best]
 assert all(r['topological_order'].index(i)<r['topological_order'].index(j) for i,j in es if i not in best and j not in best)
 n=rng.randint(1,10);w=[rng.randint(0,7) for _ in range(n)];edges=[[i,j] for i in range(n) for j in range(i+1,n) if rng.random()<.45]
 es=set(map(tuple,edges));r=run('graph.maximum_weight_clique',{'weights':w,'edges':edges})
 best=min((-sum(w[i] for i in p),list(p)) for k in range(n+1) for p in itertools.combinations(range(n),k) if all(pair in es for pair in itertools.combinations(p,2)))
 assert r=={'weight':-best[0],'vertices':best[1]}
 intervals=[sorted(rng.sample(range(-3,5),2)) for _ in range(rng.randint(0,7))]
 r=run('optimize.interval_stabbing',{'intervals':intervals})
 best=next(k for k in range(9) if any(all(any(x<=i<=y for i in p) for x,y in intervals) for p in itertools.combinations(range(-3,5),k)))
 assert r['count']==best and all(x<=r['points'][j]<=y for (x,y),j in zip(intervals,r['assignment']))
 jobs=[]
 for i in range(rng.randint(1,5)):
  begin=rng.randint(0,5);end=rng.randint(begin+1,8);jobs.append([begin,end,rng.randint(1,4)])
 @lru_cache(None)
 def possible(t,left):
  if not any(left):return True
  if t>=8 or any(left[i] and d<=t for i,(r,d,p) in enumerate(jobs)):return False
  for i,(r,d,p) in enumerate(jobs):
   if left[i] and r<=t<d:
    nxt=list(left);nxt[i]-=1
    if possible(t+1,tuple(nxt)):return True
  return possible(t+1,left)
 r=run('optimize.edf_feasibility',{'jobs':jobs});assert r['feasible']==possible(0,tuple(j[2] for j in jobs))
 occupied=set();amount=[0]*len(jobs)
 for i,s,t in r['schedule']:
  assert jobs[i][0]<=s<t<=jobs[i][1] and not any(k in occupied for k in range(s,t));occupied.update(range(s,t));amount[i]+=t-s
 assert r['unfinished']==[jobs[i][2]-amount[i] for i in range(len(jobs))]
 if r['feasible']:assert all(v is not None for v in r['completion']) and not r['missed']
 else:assert r['missed']
assert run('graph.shortest_directed_cycle',{'nodes':128,'edges':[[i,(i+1)%128] for i in range(128)]})['length']==128
assert run('graph.feedback_vertex_set',{'nodes':14,'edges':[[i,i] for i in range(14)]})['size']==14
assert run('graph.maximum_weight_clique',{'weights':[1]*18,'edges':[[i,j] for i in range(18) for j in range(i+1,18)]})['weight']==18
assert run('optimize.interval_stabbing',{'intervals':[[i,i] for i in range(256)]})['count']==256
assert run('optimize.edf_feasibility',{'jobs':[[64*i,64*(i+1),64] for i in range(64)]})['feasible']
for route,a in [
 ('graph.shortest_directed_cycle',{'nodes':129,'edges':[]}),('graph.shortest_directed_cycle',{'nodes':2,'edges':[[0,True]]}),
 ('graph.feedback_vertex_set',{'nodes':15,'edges':[]}),('graph.feedback_vertex_set',{'nodes':2,'edges':[[0,2]]}),
 ('graph.maximum_weight_clique',{'weights':[1]*19,'edges':[]}),('graph.maximum_weight_clique',{'weights':[1,2],'edges':[[0,0]]}),
 ('optimize.interval_stabbing',{'intervals':[[1,0]]}),('optimize.interval_stabbing',{'intervals':[[0,1]]*257}),
 ('optimize.edf_feasibility',{'jobs':[[0,0,1]]}),('optimize.edf_feasibility',{'jobs':[[0,4097,1]]}),('optimize.edf_feasibility',{'jobs':[[0,1,0]]}),('optimize.edf_feasibility',{'jobs':[[0,1,1]],'extra':0})]:refuse(route,a)
(root/'p11-graph8-parity.json').write_text(json.dumps(cases,separators=(',',':')))
print('Independent oracle positives',sum(c['status']=='EXECUTED' for c in cases),'negative',sum(c['status']=='REFUSED' for c in cases))
