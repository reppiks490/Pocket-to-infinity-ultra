"""Exact bounded tree ancestry and general maximum-value disjoint pairing."""
from functools import lru_cache
from pocket_executor import Route,Refused,fields
from p11_graph import integer,require
DESCRIPTIONS={
 "graph.tree_path_queries":"Answer supplied weighted-tree path, lowest common ancestor and distance queries under an explicit root; no external graph retrieval.",
 "optimize.mutual_pairing_plan":"Exact maximum-value disjoint pairing over supplied undirected compatibility edges, optional unmatched items and stable ties."
}
def lst(a,lo,hi):require(type(a)is list and lo<=len(a)<=hi);return a
def tree(a):
 fields(a,("nodes","root","edges","queries"));n=integer(a["nodes"],1,128);root=integer(a["root"],0,n-1);adj=[[]for _ in range(n)];seen=set()
 for raw in lst(a["edges"],n-1,n-1):
  i,j,w=lst(raw,3,3);i=integer(i,0,n-1);j=integer(j,0,n-1);w=integer(w,0,1000000);edge=tuple(sorted([i,j]));require(i!=j and edge not in seen);seen.add(edge);adj[i].append((j,w));adj[j].append((i,w))
 parent=[-1]*n;dep=[0]*n;dist=[0]*n;parent[root]=root;queue=[root]
 for i in queue:
  for j,w in adj[i]:
   if j==parent[i]:continue
   require(parent[j]==-1,"Edges must form one tree")
   parent[j]=i;dep[j]=dep[i]+1;dist[j]=dist[i]+w;queue.append(j)
 require(len(queue)==n,"Disconnected tree")
 def ancestors(i):
  out=[i]
  while i!=root:i=parent[i];out.append(i)
  return out
 out=[]
 for q in lst(a["queries"],1,256):
  l,r=[integer(x,0,n-1)for x in lst(q,2,2)];la=ancestors(l);ra=ancestors(r);rs=set(ra);common=next(x for x in la if x in rs);path=la[:la.index(common)+1]+ra[:ra.index(common)][::-1]
  out.append({"left":l,"right":r,"ancestor":common,"edge_distance":dep[l]+dep[r]-2*dep[common],"weighted_distance":dist[l]+dist[r]-2*dist[common],"path":path,"left_is_ancestor":common==l,"right_is_ancestor":common==r})
 return {"root":root,"queries":out,"scope":"SUPPLIED_WEIGHTED_TREE_ONLY"}
def pairing(a):
 fields(a,("items","edges"));n=integer(a["items"],1,16);edges={}
 for v in lst(a["edges"],0,n*(n-1)//2):
  i,j,w=lst(v,3,3);i=integer(i,0,n-1);j=integer(j,0,n-1);w=integer(w,0,1000000);i,j=sorted([i,j]);require(i!=j and (i,j)not in edges);edges[i,j]=w
 @lru_cache(maxsize=None)
 def dp(mask):
  if not mask:return (0,0,())
  bit=mask&-mask;i=bit.bit_length()-1;rest=mask^bit
  best=dp(rest)
  for j in range(i+1,n):
   if rest&1<<j and (i,j)in edges:
    val,count,pairs=dp(rest^1<<j);candidate=(val-edges[i,j],count-1,((i,j),)+pairs)
    if candidate<best:best=candidate
  return best
 val,count,pairs=dp((1<<n)-1);used={i for p in pairs for i in p}
 return {"total_value":-val,"pair_count":-count,"pairs":[{"left":i,"right":j,"value":edges[i,j]}for i,j in pairs],"unmatched":[i for i in range(n)if i not in used],"scope":"SUPPLIED_COMPATIBILITY_ONLY"}
def compute(route,a):
 if route=="graph.tree_path_queries":return tree(a)
 if route=="optimize.mutual_pairing_plan":return pairing(a)
 raise Refused("Unknown graph planning operation")
def schema(route):
 I=lambda l,h:{"type":"integer","minimum":l,"maximum":h}
 A=lambda v,l,h:{"type":"array","items":v,"minItems":l,"maxItems":h}
 E=A(I(0,1000000),3,3)
 if route=="graph.tree_path_queries":p={"nodes":I(1,128),"root":I(0,127),"edges":A(E,0,127),"queries":A(A(I(0,127),2,2),1,256)}
 else:p={"items":I(1,16),"edges":A(E,0,120)}
 return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,"Pocket P11 practical operations XV","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=schema(n))for n,d in DESCRIPTIONS.items()}
