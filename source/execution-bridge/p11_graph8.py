"""Bounded exact directed graph and scheduling/optimization methods."""
from collections import deque
from itertools import combinations
from pocket_executor import Route,Refused,fields
from p11_graph import integer,rows,require
DESCRIPTIONS={
'graph.shortest_directed_cycle':'Shortest nonempty directed cycle, with lexicographically stable canonical vertex sequence.',
'graph.feedback_vertex_set':'Exact smallest set of vertices whose removal makes a bounded directed graph acyclic.',
'graph.maximum_weight_clique':'Exact maximum total nonnegative vertex weight clique in a bounded undirected graph.',
'optimize.interval_stabbing':'Minimum integer points intersecting all supplied closed integer intervals.',
'optimize.edf_feasibility':'Exact feasibility of bounded preemptive single-machine integer-time jobs with releases and deadlines, using earliest deadline first.'
}
def compute(route,a):
 if route=='graph.shortest_directed_cycle':
  fields(a,('nodes','edges'));n=integer(a['nodes'],1,128);adj=[set() for _ in range(n)]
  for i,j in rows(a['edges'],2,1024):adj[integer(i,0,n-1)].add(integer(j,0,n-1))
  adj=[sorted(x) for x in adj];best=None
  for s in range(n):
   paths={s:[s]};q=deque([s])
   while q:
    i=q.popleft();p=paths[i]
    if s in adj[i] and (best is None or (len(p),p)<(len(best),best)):best=p
    if best is not None and len(p)>=len(best):continue
    for j in adj[i]:
     if j>=s and j not in paths:paths[j]=p+[j];q.append(j)
  return {'exists':best is not None,'length':len(best) if best else None,'cycle':best+[best[0]] if best else []}
 if route=='graph.feedback_vertex_set':
  fields(a,('nodes','edges'));n=integer(a['nodes'],1,14);adj=[set() for _ in range(n)]
  for i,j in rows(a['edges'],2,196):adj[integer(i,0,n-1)].add(integer(j,0,n-1))
  def acyclic(removed):
   d=[0]*n
   for i in range(n):
    if i not in removed:
     for j in adj[i]:
      if j not in removed:d[j]+=1
   q=[i for i in range(n) if i not in removed and d[i]==0]
   for i in q:
    for j in sorted(adj[i]):
     if j not in removed:
      d[j]-=1
      if d[j]==0:q.append(j)
   return q if len(q)==n-len(removed) else None
  for k in range(n+1):
   for rem in combinations(range(n),k):
    q=acyclic(set(rem))
    if q is not None:return {'size':k,'removed':list(rem),'topological_order':q}
 if route=='graph.maximum_weight_clique':
  fields(a,('weights','edges'));w=a['weights'];require(isinstance(w,list) and 1<=len(w)<=18);w=[integer(x,0,1000000) for x in w];n=len(w);adj=[0]*n
  for i,j in rows(a['edges'],2,153):i=integer(i,0,n-1);j=integer(j,0,n-1);require(i!=j);adj[i]|=1<<j;adj[j]|=1<<i
  best=[];score=0
  def visit(mask,selected,value):
   nonlocal best,score
   if value>score or value==score and selected<best:score=value;best=selected
   if value+sum(w[i] for i in range(n) if mask&(1<<i))<score:return
   while mask:
    b=mask&-mask;i=b.bit_length()-1;mask^=b;visit(mask&adj[i],selected+[i],value+w[i])
  visit((1<<n)-1,[],0)
  return {'weight':score,'vertices':best}
 if route=='optimize.interval_stabbing':
  fields(a,('intervals',));v=rows(a['intervals'],2,256);v=[(integer(x,-1000000,1000000),integer(y,-1000000,1000000)) for x,y in v];require(all(x<=y for x,y in v));p=[]
  for x,y in sorted(v,key=lambda z:(z[1],z[0])):
   if not p or p[-1]<x:p.append(y)
  return {'points':p,'count':len(p),'assignment':[next(i for i,z in enumerate(p) if x<=z<=y) for x,y in v]}
 if route=='optimize.edf_feasibility':
  fields(a,('jobs',));jobs=rows(a['jobs'],3,64);require(len(jobs)>0);jobs=[(integer(r,0,4095),integer(d,1,4096),integer(p,1,4096)) for r,d,p in jobs];require(all(r<d for r,d,p in jobs))
  remaining=[p for r,d,p in jobs];schedule=[];done=[None]*len(jobs);missed=[]
  for t in range(max(d for r,d,p in jobs)+1):
   missed=[i for i,(_,d,_) in enumerate(jobs) if d<=t and remaining[i]>0]
   if missed:break
   if not any(remaining):break
   available=[i for i,(r,d,p) in enumerate(jobs) if r<=t and remaining[i]]
   if not available:continue
   i=min(available,key=lambda i:(jobs[i][1],i));remaining[i]-=1
   if schedule and schedule[-1][0]==i and schedule[-1][2]==t:schedule[-1][2]=t+1
   else:schedule.append([i,t,t+1])
   if not remaining[i]:done[i]=t+1
  return {'feasible':not any(remaining),'schedule':schedule,'completion':done,'unfinished':remaining,'missed':missed}
 raise Refused('Unknown graph method')
def input_schema(route):
 I=lambda lo,hi:{'type':'integer','minimum':lo,'maximum':hi}
 A=lambda item,cap:{'type':'array','items':item,'maxItems':cap}
 E=lambda width,cap,lo,hi:A(dict(A(I(lo,hi),width),minItems=width),cap)
 if route=='graph.shortest_directed_cycle':p={'nodes':I(1,128),'edges':E(2,1024,0,127)}
 elif route=='graph.feedback_vertex_set':p={'nodes':I(1,14),'edges':E(2,196,0,13)}
 elif route=='graph.maximum_weight_clique':p={'weights':dict(A(I(0,1000000),18),minItems=1),'edges':E(2,153,0,17)}
 elif route=='optimize.interval_stabbing':p={'intervals':E(2,256,-1000000,1000000)}
 else:p={'jobs':dict(E(3,64,0,4096),minItems=1)}
 return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,'Pocket P11 bounded graph algorithms VIII','local_compute',lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
