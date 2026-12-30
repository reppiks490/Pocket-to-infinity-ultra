"""Bounded general graph and optimization routines, no external actions."""
from collections import deque
import heapq
from pocket_executor import Route,Refused,fields
from p11_graph import integer,rows,require
DESCRIPTIONS={
'graph.bipartite':'Exact bipartite test with deterministic two-coloring of a simple undirected graph.',
'graph.core_numbers':'Compute every vertex core number (maximum k-core membership) of a simple undirected graph.',
'graph.dominators':'Compute exact directed dominators and immediate dominators from one source; unreachable vertices explicit.',
'graph.tree_diameter':'Compute unweighted tree diameter and one deterministic longest path.',
'optimize.stable_matching':'Proposer-optimal stable matching with complete strict preference lists.',
'optimize.contiguous_partition':'Minimize maximum sum of exactly k nonempty contiguous groups of nonnegative integer jobs.',
'optimize.huffman_lengths':'Optimal binary prefix code lengths and weighted cost; deterministic ties and single-symbol length zero.',
'optimize.longest_increasing_subsequence':'Exact strictly increasing subsequence with lexicographically earliest source-index tie.',
}
FIELDS={
'graph.bipartite':['nodes','edges'],'graph.core_numbers':['nodes','edges'],
'graph.dominators':['nodes','edges','source'],'graph.tree_diameter':['nodes','edges'],
'optimize.stable_matching':['proposers','receivers'],'optimize.contiguous_partition':['values','groups'],
'optimize.huffman_lengths':['weights'],'optimize.longest_increasing_subsequence':['values']}
def vec(v,l,h,n=256):
 require(isinstance(v,list) and 1<=len(v)<=n);return [integer(x,l,h) for x in v]
def graph(a,directed=False):
 n=integer(a['nodes'],1,128);adj=[set() for _ in range(n)]
 for i,j in rows(a['edges'],2,512):
  i=integer(i,0,n-1);j=integer(j,0,n-1)
  require(i!=j,'Self loops refused');adj[i].add(j)
  if not directed:adj[j].add(i)
 return n,[sorted(x) for x in adj]
def bfs(adj,s):
 d=[-1]*len(adj);parent=[-1]*len(adj);d[s]=0;q=[s]
 for i in q:
  for j in adj[i]:
   if d[j]<0:d[j]=d[i]+1;parent[j]=i;q.append(j)
 return d,parent
def compute(route,a):
 fields(a,FIELDS[route])
 if route.startswith('graph.'):
  n,adj=graph(a,route=='graph.dominators')
  if route=='graph.bipartite':
   c=[-1]*n
   for i in range(n):
    if c[i]>=0:continue
    c[i]=0;q=[i]
    for u in q:
     for v in adj[u]:
      if c[v]<0:c[v]=1-c[u];q.append(v)
      elif c[v]==c[u]:return {'bipartite':False,'colors':[]}
   return {'bipartite':True,'colors':c}
  if route=='graph.core_numbers':
   d=[len(x) for x in adj];done=set()
   for _ in range(n):
    u=min((i for i in range(n) if i not in done),key=lambda i:(d[i],i));done.add(u)
    for v in adj[u]:
     if v not in done and d[v]>d[u]:d[v]-=1
   return {'core_numbers':d,'degeneracy':max(d)}
  if route=='graph.dominators':
   s=integer(a['source'],0,n-1);d,_=bfs(adj,s);reachable={i for i in range(n) if d[i]>=0}
   pred=[[] for _ in range(n)]
   for i,r in enumerate(adj):
    for j in r:pred[j].append(i)
   dom=[({s} if i==s else set(reachable)) if i in reachable else set() for i in range(n)]
   for _ in range(n):
    changed=False
    for i in sorted(reachable-{s}):
     ps=[dom[j] for j in pred[i] if j in reachable];v={i}|set.intersection(*ps)
     if v!=dom[i]:dom[i]=v;changed=True
    if not changed:break
   else:raise Refused('Dominator convergence bound')
   immediate=[None]*n
   for i in reachable-{s}:
    cand=dom[i]-{i};immediate[i]=max(cand,key=lambda j:(len(dom[j]),-j))
   return {'dominators':[sorted(v) for v in dom],'immediate':immediate}
  if route=='graph.tree_diameter':
   require(sum(map(len,adj))==2*(n-1),'Require a tree')
   d,_=bfs(adj,0);require(min(d)>=0,'Require connected tree');s=max(range(n),key=lambda i:(d[i],-i))
   d,p=bfs(adj,s);t=max(range(n),key=lambda i:(d[i],-i));path=[t]
   while path[-1]!=s:path.append(p[path[-1]])
   return {'diameter':d[t],'path':path[::-1]}
 if route=='optimize.stable_matching':
  p=a['proposers'];r=a['receivers'];require(isinstance(p,list) and 1<=len(p)<=40);n=len(p)
  require(isinstance(r,list) and len(r)==n)
  p=[vec(x,0,n-1,n) for x in rows(p,n,40)];r=[vec(x,0,n-1,n) for x in rows(r,n,40)]
  require(all(len(set(x))==n for x in p+r),'Complete strict permutations required')
  rank=[{v:j for j,v in enumerate(x)} for x in r];partner=[-1]*n;next_idx=[0]*n;q=deque(range(n))
  while q:
   i=q.popleft();j=p[i][next_idx[i]];next_idx[i]+=1;old=partner[j]
   if old<0 or rank[j][i]<rank[j][old]:
    partner[j]=i
    if old>=0:q.append(old)
   else:q.append(i)
  out=[0]*n
  for j,i in enumerate(partner):out[i]=j
  return {'proposer_to_receiver':out}
 if route=='optimize.contiguous_partition':
  v=vec(a['values'],0,10**6,128);n=len(v);k=integer(a['groups'],1,min(32,n));pre=[0]
  for x in v:pre.append(pre[-1]+x)
  dp=[[None]*(n+1) for _ in range(k+1)];prev=[[None]*(n+1) for _ in range(k+1)];dp[0][0]=0
  for g in range(1,k+1):
   for i in range(g,n+1):
    for j in range(g-1,i):
     if dp[g-1][j] is None:continue
     val=max(dp[g-1][j],pre[i]-pre[j])
     if dp[g][i] is None or val<dp[g][i]:dp[g][i]=val;prev[g][i]=j
  cuts=[n];i=n
  for g in range(k,0,-1):i=prev[g][i];cuts.append(i)
  return {'max_sum':dp[k][n],'boundaries':cuts[::-1]}
 if route=='optimize.huffman_lengths':
  w=vec(a['weights'],1,10**6);n=len(w);q=[(x,i,[i]) for i,x in enumerate(w)];heapq.heapify(q);lengths=[0]*n
  while len(q)>1:
   x,i,a1=heapq.heappop(q);y,j,b=heapq.heappop(q);c=a1+b
   for u in c:lengths[u]+=1
   heapq.heappush(q,(x+y,min(i,j),c))
  return {'lengths':lengths,'weighted_cost':sum(x*l for x,l in zip(w,lengths))}
 if route=='optimize.longest_increasing_subsequence':
  v=vec(a['values'],-10**9,10**9);n=len(v);dp=[1]*n
  for i in range(n-1,-1,-1):dp[i]=1+max((dp[j] for j in range(i+1,n) if v[j]>v[i]),default=0)
  rem=max(dp);indices=[]
  for i in range(n):
   if rem and dp[i]>=rem and (not indices or v[i]>v[indices[-1]]):indices.append(i);rem-=1
  return {'length':len(indices),'indices':indices,'values':[v[i] for i in indices]}
 raise Refused('Unknown graph method')
def input_schema(name):
 I=lambda lo,hi:{'type':'integer','minimum':lo,'maximum':hi}
 A=lambda item,n,m=0:{'type':'array','items':item,'maxItems':n,'minItems':m}
 if name.startswith('graph.'):
  p={'nodes':I(1,128),'edges':A(A(I(0,127),2,2),512)}
  if name=='graph.dominators':p['source']=I(0,127)
 elif name=='optimize.stable_matching':p={'proposers':A(A(I(0,39),40,1),40,1),'receivers':A(A(I(0,39),40,1),40,1)}
 elif name=='optimize.contiguous_partition':p={'values':A(I(0,10**6),128,1),'groups':I(1,32)}
 elif name=='optimize.huffman_lengths':p={'weights':A(I(1,10**6),256,1)}
 else:p={'values':A(I(-10**9,10**9),256,1)}
 return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,'Pocket P11 bounded graph algorithms III','local_compute',lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
