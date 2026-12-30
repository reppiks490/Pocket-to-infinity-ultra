"""Exact hierarchy rollups and precedence-constrained weighted completion planning."""
from pocket_executor import Route,Refused,fields
from p11_graph import integer,require
DESCRIPTIONS={
 "graph.tree_subtree_rollup":"Aggregate supplied own weights and counts into every subtree of one rooted hierarchy, including depth and leaf witnesses.",
 "optimize.precedence_weighted_completion":"Exact single-resource nonpreemptive job order minimizing sum of supplied weights times completion times, respecting precedence constraints."
}
def lst(a,lo,hi):require(type(a)is list and lo<=len(a)<=hi);return a
def rollup(a):
 fields(a,("parents","weights"));n=len(lst(a["parents"],1,128));p=[integer(i,-1,n-1)for i in a["parents"]];w=[integer(i,0,1000000)for i in lst(a["weights"],n,n)]
 roots=[i for i,j in enumerate(p)if j==-1];require(len(roots)==1,"One hierarchy root required");root=roots[0];children=[[]for _ in range(n)]
 for i,j in enumerate(p):
  if j>=0:require(i!=j,"Self parent refused");children[j].append(i)
 order=[root];depth=[0]*n;path_weight=w[:];seen={root}
 for i in order:
  for j in children[i]:
   require(j not in seen,"Cyclic hierarchy");seen.add(j);depth[j]=depth[i]+1;path_weight[j]=path_weight[i]+w[j];order.append(j)
 require(len(order)==n,"Disconnected or cyclic hierarchy")
 counts=[1]*n;sums=w[:];leaves=[int(not c)for c in children]
 for i in reversed(order):
  j=p[i]
  if j>=0:counts[j]+=counts[i];sums[j]+=sums[i];leaves[j]+=leaves[i]
 return {"root":root,"total_weight":sums[root],"leaf_count":leaves[root],"rows":[{"node":i,"parent":None if p[i]<0 else p[i],"depth":depth[i],"own_weight":w[i],"subtree_weight":sums[i],"subtree_count":counts[i],"subtree_leaves":leaves[i],"root_path_weight":path_weight[i]}for i in range(n)],"scope":"SUPPLIED_HIERARCHY_ONLY"}
def schedule(a):
 fields(a,("jobs","precedence"));jobs=[]
 for v in lst(a["jobs"],1,16):
  fields(v,("duration","weight"));jobs.append((integer(v["duration"],1,10000),integer(v["weight"],0,1000000)))
 n=len(jobs);req=[0]*n
 for v in lst(a["precedence"],0,256):
  i,j=[integer(x,0,n-1)for x in lst(v,2,2)];req[j]|=1<<i
 N=1<<n;dp=[None]*N;dp[0]=(0,());tot=[0]*N
 for mask in range(1,N):
  bit=mask&-mask;tot[mask]=tot[mask^bit]+jobs[bit.bit_length()-1][0]
 for mask in range(N):
  state=dp[mask]
  if state is None:continue
  cost,order=state
  for j,(d,w) in enumerate(jobs):
   bit=1<<j
   if mask&bit or req[j]&~mask:continue
   nxt=mask|bit;candidate=(cost+w*tot[nxt],order+(j,))
   if dp[nxt] is None or candidate<dp[nxt]:dp[nxt]=candidate
 if dp[-1] is None:return {"feasible":False,"total_weighted_completion":None,"order":[],"schedule":[],"scope":"SUPPLIED_PRECEDENCE_ONLY"}
 cost,order=dp[-1];t=0;out=[]
 for j in order:
  d,w=jobs[j];end=t+d;out.append({"job":j,"start":t,"finish":end,"weight":w,"weighted_completion":w*end});t=end
 return {"feasible":True,"total_weighted_completion":cost,"order":list(order),"schedule":out,"scope":"SUPPLIED_PRECEDENCE_ONLY"}
def compute(route,a):
 if route=="graph.tree_subtree_rollup":return rollup(a)
 if route=="optimize.precedence_weighted_completion":return schedule(a)
 raise Refused("Unknown graph planning operation")
def schema(route):
 I=lambda l,h:{"type":"integer","minimum":l,"maximum":h}
 A=lambda v,l,h:{"type":"array","items":v,"minItems":l,"maxItems":h}
 def O(p):return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
 if route=="graph.tree_subtree_rollup":p={"parents":A(I(-1,127),1,128),"weights":A(I(0,1000000),1,128)}
 else:p={"jobs":A(O({"duration":I(1,10000),"weight":I(0,1000000)}),1,16),"precedence":A(A(I(0,15),2,2),0,256)}
 return O(p)
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,"Pocket P11 practical operations XVI","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=schema(n))for n,d in DESCRIPTIONS.items()}
