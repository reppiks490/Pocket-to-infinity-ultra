"""Bounded deterministic graph and combinatorial optimization wave seven."""
from functools import cmp_to_key
from math import comb
from pocket_executor import Route,Refused,fields
from p11_graph import integer,rows,require
DESCRIPTIONS={
'graph.topological_order_count':'Count all valid topological orders for a small directed graph; cyclic graphs have zero.',
'graph.k_shortest_simple_paths':'Enumerate the first k distinct simple paths in a small directed graph, ordered by weight and lexicographic vertex sequence.',
'optimize.optimal_bst':'Construct the optimal ordered binary search tree for supplied nonnegative successful-search frequencies.',
'optimize.smith_order':'Optimal single-machine job order minimizing total weighted completion time without release times.',
'optimize.bottleneck_assignment':'Exact square assignment minimizing the largest assigned cost, with deterministic matching.'}
def compute(route,a):
 if route=='graph.topological_order_count':
  fields(a,('nodes','edges'));n=integer(a['nodes'],1,18);pred=[0]*n;parent=list(range(n))
  def root(i):
   while parent[i]!=i:i=parent[i]
   return i
  for i,j in rows(a['edges'],2,324):
   i=integer(i,0,n-1);j=integer(j,0,n-1);pred[j]|=1<<i;parent[root(i)]=root(j)
  components={}
  for i in range(n):components.setdefault(root(i),[]).append(i)
  total=1;processed=0
  # No precedence edges cross weak components. Their independent valid
  # orders interleave in exactly binomial(processed+size,size) ways.
  for nodes in components.values():
   m=len(nodes);local=[sum(1<<k for k,v in enumerate(nodes) if pred[i]&(1<<v)) for i in nodes];N=1<<m;dp=[0]*N;dp[0]=1
   for mask in range(N):
    if not dp[mask]:continue
    for i in range(m):
     bit=1<<i
     if not mask&bit and local[i]&mask==local[i]:dp[mask|bit]+=dp[mask]
   if not dp[-1]:return {'count':0,'acyclic':False}
   total*=dp[-1]*comb(processed+m,m);processed+=m
  return {'count':total,'acyclic':True}
 if route=='graph.k_shortest_simple_paths':
  fields(a,('nodes','edges','source','sink','k'));n=integer(a['nodes'],2,8);s=integer(a['source'],0,n-1);t=integer(a['sink'],0,n-1);require(s!=t);k=integer(a['k'],1,20);adj=[{} for _ in range(n)]
  for i,j,c in rows(a['edges'],3,128):
   i=integer(i,0,n-1);j=integer(j,0,n-1);c=integer(c,0,1000000);require(i!=j)
   adj[i][j]=min(c,adj[i].get(j,c))
  best=[];seen_count=0
  def visit(i,mask,path,cost):
   nonlocal seen_count
   if i==t:
    seen_count+=1;best.append((cost,path));best.sort()
    if len(best)>k:best.pop()
    return
   for j,c in sorted(adj[i].items()):
    if not mask&(1<<j):visit(j,mask|(1<<j),path+[j],cost+c)
  visit(s,1<<s,[s],0)
  return {'paths':[{'vertices':path,'cost':cost} for cost,path in best],'total_simple_paths':seen_count}
 if route=='optimize.optimal_bst':
  fields(a,('frequencies',));f=a['frequencies'];require(isinstance(f,list) and 1<=len(f)<=48);f=[integer(x,0,1000000) for x in f];n=len(f)
  prefix=[0]
  for v in f:prefix.append(prefix[-1]+v)
  cost=[[0]*(n+1) for _ in range(n+1)];roots=[[-1]*(n+1) for _ in range(n+1)]
  for span in range(1,n+1):
   for i in range(n-span+1):
    j=i+span;v,k=min((cost[i][k]+cost[k+1][j],k) for k in range(i,j));cost[i][j]=v+prefix[j]-prefix[i];roots[i][j]=k
  parent=[None]*n;depth=[0]*n
  def build(i,j,p,d):
   if i==j:return
   k=roots[i][j];parent[k]=p;depth[k]=d;build(i,k,k,d+1);build(k+1,j,k,d+1)
  build(0,n,None,1)
  return {'root':roots[0][n],'parent':parent,'depth':depth,'weighted_comparisons':cost[0][n]}
 if route=='optimize.smith_order':
  fields(a,('jobs',));jobs=rows(a['jobs'],2,256);require(len(jobs)>=1);jobs=[(integer(p,1,100000),integer(w,0,100000)) for p,w in jobs]
  def compare(i,j):
   p,w=jobs[i];q,v=jobs[j];delta=p*v-q*w
   return -1 if delta<0 else 1 if delta>0 else i-j
  order=sorted(range(len(jobs)),key=cmp_to_key(compare));finish=0;completion=[0]*len(jobs);cost=0
  for i in order:p,w=jobs[i];finish+=p;completion[i]=finish;cost+=finish*w
  return {'order':order,'completion':completion,'weighted_completion':cost}
 if route=='optimize.bottleneck_assignment':
  fields(a,('costs',));m=a['costs'];require(isinstance(m,list) and 1<=len(m)<=40);n=len(m);m=[[integer(x,-1000000,1000000) for x in row] for row in rows(m,n,40)]
  levels=sorted({v for r in m for v in r})
  def match(limit):
   mate=[-1]*n
   def aug(i,seen):
    for j,c in enumerate(m[i]):
     if c>limit or j in seen:continue
     seen.add(j)
     if mate[j]<0 or aug(mate[j],seen):mate[j]=i;return True
    return False
   if not all(aug(i,set()) for i in range(n)):return None
   return sorted([[i,j] for j,i in enumerate(mate)])
  lo=0;hi=len(levels)-1
  while lo<hi:
   k=(lo+hi)//2
   if match(levels[k]) is not None:hi=k
   else:lo=k+1
  return {'bottleneck':levels[lo],'assignment':match(levels[lo])}
 raise Refused('Unknown graph operation')
def input_schema(route):
 I=lambda lo,hi:{'type':'integer','minimum':lo,'maximum':hi}
 A=lambda item,cap:{'type':'array','items':item,'maxItems':cap}
 E=lambda width,cap,hi:A(dict(A(I(0,hi),width),minItems=width),cap)
 if route=='graph.topological_order_count':p={'nodes':I(1,18),'edges':E(2,324,17)}
 elif route=='graph.k_shortest_simple_paths':p={'nodes':I(2,8),'edges':E(3,128,1000000),'source':I(0,7),'sink':I(0,7),'k':I(1,20)}
 elif route=='optimize.optimal_bst':p={'frequencies':dict(A(I(0,1000000),48),minItems=1)}
 elif route=='optimize.smith_order':p={'jobs':dict(E(2,256,100000),minItems=1)}
 else:p={'costs':dict(A(dict(A(I(-1000000,1000000),40),minItems=1),40),minItems=1)}
 return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,'Pocket P11 bounded graph algorithms VII','local_compute',lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
