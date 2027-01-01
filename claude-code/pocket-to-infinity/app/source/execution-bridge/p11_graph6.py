"""Exact bounded graph and discrete optimization algorithms, wave six."""
from collections import deque
from pocket_executor import Route,Refused,fields
from p11_graph import integer,rows,require
DESCRIPTIONS={
'graph.transitive_closure':'Reachability of directed vertices by nonempty paths, including cycles and self-loops.',
'graph.minimum_cost_flow':'Minimum-cost fixed-quantity integral flow, nonnegative original costs; reports partial feasible quantity if insufficient.',
'graph.exact_coloring':'Find exact chromatic number and valid deterministic coloring of a bounded simple undirected graph.',
'optimize.bin_packing_exact':'Exact minimum number of equal-capacity bins for bounded positive integer item sizes.',
'optimize.exact_cover':'Find a disjoint exact cover of bounded universe by candidate subsets, minimizing number of rows with stable ties.'}
def compute(route,a):
 if route=='graph.transitive_closure':
  fields(a,('nodes','edges'));n=integer(a['nodes'],1,128);adj=[set() for _ in range(n)]
  for i,j in rows(a['edges'],2,1024):adj[integer(i,0,n-1)].add(integer(j,0,n-1))
  result=[]
  for i in range(n):
   seen=set(adj[i]);q=deque(sorted(seen))
   while q:
    v=q.popleft()
    for j in sorted(adj[v]-seen):seen.add(j);q.append(j)
   result.append(sorted(seen))
  return {'reachable':result}
 if route=='graph.minimum_cost_flow':
  fields(a,('nodes','edges','source','sink','quantity'));n=integer(a['nodes'],2,24);s=integer(a['source'],0,n-1);t=integer(a['sink'],0,n-1);require(s!=t)
  target=integer(a['quantity'],0,64);adj=[[] for _ in range(n)];orig=[]
  for i,j,cap,c in rows(a['edges'],4,128):
   i=integer(i,0,n-1);j=integer(j,0,n-1);require(i!=j);cap=integer(cap,0,64);c=integer(c,0,1000000)
   orig.append((i,len(adj[i]),cap));adj[i].append([j,len(adj[j]),cap,c]);adj[j].append([i,len(adj[i])-1,0,-c])
  flow=total=0
  # Each augmentation sends a positive integer amount, at most target rounds.
  while flow<target:
   d=[None]*n;parent=[None]*n;d[s]=0
   for _ in range(n-1):
    change=False
    for i in range(n):
     if d[i] is None:continue
     for k,(j,rev,cap,c) in enumerate(adj[i]):
      if cap and (d[j] is None or d[i]+c<d[j]):d[j]=d[i]+c;parent[j]=(i,k);change=True
    if not change:break
   if d[t] is None:break
   # Check residual consistency: predecessor must lead to source in bounded hops.
   path=[];j=t
   while j!=s:
    require(parent[j] is not None and len(path)<n,'Residual predecessor inconsistent');i,k=parent[j];path.append((i,k));j=i
   send=min([target-flow]+[adj[i][k][2] for i,k in path])
   for i,k in path:
    j,rev,cap,c=adj[i][k];adj[i][k][2]-=send;adj[j][rev][2]+=send;total+=send*c
   flow+=send
  return {'requested':target,'delivered':flow,'complete':flow==target,'cost':total,'edge_flows':[cap-adj[i][k][2] for i,k,cap in orig]}
 if route=='graph.exact_coloring':
  fields(a,('nodes','edges'));n=integer(a['nodes'],1,14);adj=[set() for _ in range(n)]
  for i,j in rows(a['edges'],2,91):i=integer(i,0,n-1);j=integer(j,0,n-1);require(i!=j);adj[i].add(j);adj[j].add(i)
  order=sorted(range(n),key=lambda i:(-len(adj[i]),i));colors=[-1]*n
  # DSATUR dynamic order and symmetry breaking for new color labels.
  def search(used,k,left):
   if not left:return True
   i=min(left,key=lambda v:(-len({colors[j] for j in adj[v] if colors[j]>=0}),-len(adj[v]),v));bad={colors[j] for j in adj[i]};rem=left-{i}
   for c in range(min(k,used+1)):
    if c in bad:continue
    colors[i]=c
    if search(max(used,c+1),k,rem):return True
   colors[i]=-1;return False
  for k in range(1,n+1):
   colors[:]=[-1]*n
   if search(0,k,set(order)):return {'chromatic_number':k,'colors':colors}
 if route=='optimize.bin_packing_exact':
  fields(a,('capacity','items'));cap=integer(a['capacity'],1,1000000);items=a['items'];require(isinstance(items,list) and 1<=len(items)<=14)
  items=[integer(x,1,cap) for x in items];order=sorted(range(len(items)),key=lambda i:(-items[i],i));best=[[i] for i in order];bins=[];loads=[]
  def search(k):
   nonlocal best
   if k==len(order):
    if len(bins)<len(best):best=[x[:] for x in bins]
    return
   if len(bins)>=len(best):return
   i=order[k];x=items[i];seen=set()
   for j,load in enumerate(loads):
    if load in seen or load+x>cap:continue
    seen.add(load);loads[j]+=x;bins[j].append(i);search(k+1);bins[j].pop();loads[j]-=x
   bins.append([i]);loads.append(x);search(k+1);bins.pop();loads.pop()
  search(0);return {'count':len(best),'bins':best,'loads':[sum(items[i] for i in b) for b in best]}
 if route=='optimize.exact_cover':
  fields(a,('universe','sets'));n=integer(a['universe'],1,64);sets=a['sets'];require(isinstance(sets,list) and len(sets)<=18 and all(isinstance(x,list) and 1<=len(x)<=64 for x in sets))
  masks=[]
  for group in sets:
   mask=0
   for x in group:mask|=1<<integer(x,0,n-1)
   masks.append(mask)
  full=(1<<n)-1;best=None
  def visit(i,mask,chosen):
   nonlocal best
   if mask==full:
    if best is None or (len(chosen),chosen)<(len(best),best):best=chosen
    return
   if i==len(masks) or best is not None and len(chosen)>=len(best):return
   if mask&masks[i]==0:visit(i+1,mask|masks[i],chosen+[i])
   visit(i+1,mask,chosen)
  visit(0,0,[]);return {'possible':best is not None,'count':len(best) if best is not None else None,'selected':best or []}
 raise Refused('Unknown graph operation')
def input_schema(route):
 I=lambda lo,hi:{'type':'integer','minimum':lo,'maximum':hi}
 A=lambda item,cap:{'type':'array','items':item,'maxItems':cap}
 E=lambda width,cap,hi:A(dict(A(I(0,hi),width),minItems=width),cap)
 if route=='graph.transitive_closure':p={'nodes':I(1,128),'edges':E(2,1024,127)}
 elif route=='graph.minimum_cost_flow':p={'nodes':I(2,24),'edges':E(4,128,1000000),'source':I(0,23),'sink':I(0,23),'quantity':I(0,64)}
 elif route=='graph.exact_coloring':p={'nodes':I(1,14),'edges':E(2,91,13)}
 elif route=='optimize.bin_packing_exact':p={'capacity':I(1,1000000),'items':dict(A(I(1,1000000),14),minItems=1)}
 else:p={'universe':I(1,64),'sets':A(dict(A(I(0,63),64),minItems=1),18)}
 return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,'Pocket P11 bounded graph algorithms VI','local_compute',lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
