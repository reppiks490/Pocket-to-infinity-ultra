"""Practical exact bounded project scheduling and abstract logistics."""
from itertools import product
from pocket_executor import Route,Refused,fields
from p11_graph import integer,rows,require
DESCRIPTIONS={
'optimize.project_time_windows':'Earliest/latest feasible task starts, finishes, slack and conflicts for a DAG with releases and deadlines.',
'optimize.project_crash_deadline':'Choose least-cost discrete task durations meeting a precedence-only project deadline.',
'optimize.project_resource_schedule':'Exact bounded nonpreemptive precedence schedule with one renewable integer resource and makespan.',
'optimize.delivery_tour':'Exact minimum-cost abstract closed visiting tour on bounded supplied asymmetric matrix, starting at designated depot.',
'optimize.parallel_machine_schedule':'Exact minimum makespan on bounded identical parallel machines without release or precedence constraints.'
}
def vals(v,lo,hi,cap):
 require(isinstance(v,list) and 1<=len(v)<=cap);return [integer(x,lo,hi) for x in v]
def dag(n,edges):
 pred=[set() for _ in range(n)];succ=[set() for _ in range(n)]
 for i,j in rows(edges,2,min(n*n,256)):i=integer(i,0,n-1);j=integer(j,0,n-1);pred[j].add(i);succ[i].add(j)
 d=list(map(len,pred));q=[i for i in range(n) if not d[i]]
 for i in q:
  for j in sorted(succ[i]):
   d[j]-=1
   if not d[j]:q.append(j)
 require(len(q)==n,'Acyclic precedence required')
 return pred,succ,q
def earliest(d,pred,order,releases):
 s=[0]*len(d);end=[0]*len(d)
 for i in order:s[i]=max([releases[i]]+[end[j] for j in pred[i]]);end[i]=s[i]+d[i]
 return s,end
def compute(route,a):
 if route=='optimize.project_time_windows':
  fields(a,('durations','edges','releases','deadlines'));d=vals(a['durations'],1,4096,64);n=len(d);r=vals(a['releases'],0,4096,64);dead=vals(a['deadlines'],1,4096,64);require(len(r)==len(dead)==n);pred,succ,q=dag(n,a['edges'])
  s,end=earliest(d,pred,q,r);late=[0]*n
  for i in reversed(q):late[i]=min([dead[i]]+[late[j] for j in succ[i]])-d[i]
  slack=[late[i]-s[i] for i in range(n)];conflict=[i for i,v in enumerate(slack) if v<0]
  return {'feasible':not conflict,'earliest_start':s,'earliest_finish':end,'latest_start':late,'slack':slack,'conflicts':conflict,'makespan':max(end)}
 if route=='optimize.project_crash_deadline':
  fields(a,('options','edges','deadline'));opts=a['options'];require(isinstance(opts,list) and 1<=len(opts)<=8);n=len(opts);opts=[[(integer(d,1,32),integer(c,0,1000000)) for d,c in rows(v,2,3)] for v in opts];require(all(opts));pred,_,q=dag(n,a['edges']);deadline=integer(a['deadline'],1,256);best=None
  for indices in product(*(range(len(o)) for o in opts)):
   d=[opts[i][j][0] for i,j in enumerate(indices)];cost=sum(opts[i][j][1] for i,j in enumerate(indices));s,e=earliest(d,pred,q,[0]*n);f=max(e)
   if f<=deadline and (best is None or (cost,f,indices)<best[:3]):best=(cost,f,indices,d,s,e)
  if best is None:return {'feasible':False,'cost':None,'makespan':None,'choices':[],'durations':[],'starts':[],'finishes':[]}
  cost,f,indices,d,s,e=best;return {'feasible':True,'cost':cost,'makespan':f,'choices':list(indices),'durations':d,'starts':s,'finishes':e}
 if route=='optimize.project_resource_schedule':
  fields(a,('durations','demands','capacity','edges'));d=vals(a['durations'],1,16,8);n=len(d);cap=integer(a['capacity'],1,16);w=vals(a['demands'],1,cap,8);require(len(w)==n);pred,_,order=dag(n,a['edges']);h=sum(d);usage=[0]*h;s=[0]*n;e=[0]*n
  # Enumerate all precedence-feasible priority lists under serial schedule generation.
  # For a regular makespan objective, an optimal active schedule has a representing list.
  best=h;best_s=[0]*n;best_e=[0]*n;clock=0
  for i in order:best_s[i]=clock;clock+=d[i];best_e[i]=clock
  def search(done,peak):
   nonlocal best,best_s,best_e
   if len(done)==n:
    if peak<best:best=peak;best_s=s[:];best_e=e[:]
    return
   if peak>=best:return
   for i in range(n):
    if i in done or not pred[i]<=done:continue
    st=max([0]+[e[j] for j in pred[i]])
    while st+d[i]<=best and any(usage[t]+w[i]>cap for t in range(st,st+d[i])):st+=1
    if st+d[i]>best:continue
    s[i]=st;e[i]=st+d[i]
    for t in range(st,e[i]):usage[t]+=w[i]
    search(done|{i},max(peak,e[i]))
    for t in range(st,e[i]):usage[t]-=w[i]
  search(set(),0)
  load=[0]*best
  for i in range(n):
   for t in range(best_s[i],best_e[i]):load[t]+=w[i]
  return {'makespan':best,'starts':best_s,'finishes':best_e,'resource_load':load}
 if route=='optimize.delivery_tour':
  fields(a,('costs','depot'));m=a['costs'];require(isinstance(m,list) and 2<=len(m)<=12);n=len(m);m=[[integer(x,0,1000000) for x in row] for row in rows(m,n,12)];depot=integer(a['depot'],0,n-1);nodes=[i for i in range(n) if i!=depot];N=1<<len(nodes)
  dp=[{} for _ in range(N)]
  for i,j in enumerate(nodes):dp[1<<i][i]=(m[depot][j],[depot,j])
  for mask in range(1,N):
   for i,(cost,path) in dp[mask].items():
    for j,k in enumerate(nodes):
     if not mask&(1<<j):
      z=(cost+m[nodes[i]][k],path+[k]);new=mask|(1<<j)
      if j not in dp[new] or z<dp[new][j]:dp[new][j]=z
  cost,path=min((v+m[nodes[i]][depot],p+[depot]) for i,(v,p) in dp[-1].items())
  return {'cost':cost,'tour':path}
 if route=='optimize.parallel_machine_schedule':
  fields(a,('durations','machines'));d=vals(a['durations'],1,100000,14);n=len(d);m=integer(a['machines'],1,4);order=sorted(range(n),key=lambda i:(-d[i],i));loads=[0]*m;groups=[[] for _ in range(m)]
  for i in order:j=min(range(m),key=lambda j:(loads[j],j));loads[j]+=d[i];groups[j].append(i)
  best=max(loads);best_groups=[v[:] for v in groups];best_loads=loads[:];loads=[0]*m;groups=[[] for _ in range(m)];lower=max(max(d),(sum(d)+m-1)//m)
  def search(k):
   nonlocal best,best_groups,best_loads
   if best==lower:return
   if k==n:
    v=max(loads)
    if v<best:best=v;best_groups=[g[:] for g in groups];best_loads=loads[:]
    return
   i=order[k];seen=set()
   for j in sorted(range(m),key=lambda j:(loads[j],j)):
    old=loads[j]
    if old in seen or old+d[i]>=best:continue
    seen.add(old);loads[j]+=d[i];groups[j].append(i);search(k+1);groups[j].pop();loads[j]=old
  search(0);return {'makespan':best,'machines':best_groups,'loads':best_loads}
 raise Refused('Unknown project optimization')
def input_schema(route):
 I=lambda lo,hi:{'type':'integer','minimum':lo,'maximum':hi}
 A=lambda item,cap,minimum=0:{'type':'array','items':item,'maxItems':cap,'minItems':minimum}
 E=lambda width,cap,hi:A(A(I(0,hi),width,width),cap)
 if route=='optimize.project_time_windows':p={'durations':A(I(1,4096),64,1),'edges':E(2,256,63),'releases':A(I(0,4096),64,1),'deadlines':A(I(1,4096),64,1)}
 elif route=='optimize.project_crash_deadline':p={'options':A(A(A(I(0,1000000),2,2),3,1),8,1),'edges':E(2,64,7),'deadline':I(1,256)}
 elif route=='optimize.project_resource_schedule':p={'durations':A(I(1,16),8,1),'demands':A(I(1,16),8,1),'capacity':I(1,16),'edges':E(2,64,7)}
 elif route=='optimize.delivery_tour':p={'costs':A(A(I(0,1000000),12,2),12,2),'depot':I(0,11)}
 else:p={'durations':A(I(1,100000),14,1),'machines':I(1,4)}
 return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,'Pocket P11 project/logistics IX','local_compute',lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
