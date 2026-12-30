"""Practical bounded dependency repair and constraint scheduling, wave ten."""
from itertools import permutations
from pocket_executor import Route,Refused,fields
from p11_graph import integer,rows,require
DESCRIPTIONS={
'optimize.maintenance_windows':'Exact earliest completion of bounded nonpreemptive jobs with release/deadline and sequence-dependent setup.',
'optimize.room_booking_assignment':'Exact feasible assignment of fixed bookings to available heterogeneous rooms, minimizing unused capacity.',
'optimize.delivery_time_windows':'Exact abstract closed delivery tour with service durations, time windows and waiting.',
'graph.minimum_feedback_edges':'Exact minimum directed dependency-edge removal set, returning a stable acyclic remaining order.'
}
def matrix(a,n,cap,hi):
 return [[integer(x,0,hi) for x in row] for row in rows(a,n,cap)]
def compute(route,a):
 if route=='optimize.maintenance_windows':
  fields(a,('jobs','setup'));jobs=rows(a['jobs'],3,8);require(len(jobs)>=1);jobs=[(integer(r,0,4095),integer(d,1,4096),integer(p,1,4096)) for r,d,p in jobs];n=len(jobs);require(all(r<d for r,d,p in jobs));setup=matrix(a['setup'],n,8,4096);require(len(setup)==n);best=None
  def visit(mask,order,finish,schedule):
   nonlocal best
   if best is not None and finish>=best[0]:return
   if len(order)==n:best=(finish,order,schedule);return
   for i,(r,d,p) in enumerate(jobs):
    if mask&(1<<i):continue
    change=setup[order[-1]][i] if order else 0;start=max(r,finish+change);end=start+p
    if end<=d:visit(mask|(1<<i),order+[i],end,schedule+[[i,start,end,change]])
  visit(0,[],0,[])
  return {'feasible':best is not None,'finish':best[0] if best else None,'order':best[1] if best else [],'schedule':best[2] if best else []}
 if route=='optimize.room_booking_assignment':
  fields(a,('bookings','rooms'));b=rows(a['bookings'],3,8);require(b);b=[(integer(s,0,4095),integer(e,1,4096),integer(k,1,10000)) for s,e,k in b];require(all(s<e for s,e,k in b));rooms=rows(a['rooms'],3,5);require(rooms);rooms=[(integer(s,0,4095),integer(e,1,4096),integer(k,1,10000)) for s,e,k in rooms];require(all(s<e for s,e,k in rooms));n=len(b);m=len(rooms)
  allowed=[[j for j,(s,e,c) in enumerate(rooms) if s<=x and y<=e and k<=c] for x,y,k in b];order=sorted(range(n),key=lambda i:(len(allowed[i]),b[i][0],i));best=None;assigned=[-1]*n;used=[[] for _ in rooms]
  if any(not x for x in allowed):return {'feasible':False,'unused_capacity':None,'room_by_booking':[]}
  # Relax overlap constraints to bound the minimum possible remaining cost.
  # Among equal-cost completions, the componentwise smallest possible room
  # assignment is a lexicographic lower bound, even when overlap prevents it.
  suffix=[0]*(n+1)
  for pos in range(n-1,-1,-1):
   i=order[pos];suffix[pos]=suffix[pos+1]+min(rooms[j][2]-b[i][2] for j in allowed[i])
  def visit(pos,cost):
   nonlocal best
   if best is not None:
    lower=cost+suffix[pos]
    if lower>best[0] or lower==best[0] and [assigned[i] if assigned[i]>=0 else allowed[i][0] for i in range(n)]>=best[1]:return
   if pos==n:
    z=(cost,assigned[:])
    if best is None or z<best:best=z
    return
   i=order[pos];s,e,k=b[i]
   for j in allowed[i]:
    if any(s<b[x][1] and b[x][0]<e for x in used[j]):continue
    assigned[i]=j;used[j].append(i);visit(pos+1,cost+rooms[j][2]-k);used[j].pop();assigned[i]=-1
  visit(0,0)
  return {'feasible':best is not None,'unused_capacity':best[0] if best else None,'room_by_booking':best[1] if best else []}
 if route=='optimize.delivery_time_windows':
  fields(a,('travel','windows','service','depot'));m=a['travel'];require(isinstance(m,list) and 2<=len(m)<=9);n=len(m);m=matrix(m,n,9,4096);w=rows(a['windows'],2,9);require(len(w)==n);w=[(integer(x,0,4096),integer(y,0,4096)) for x,y in w];require(all(x<=y for x,y in w));s=a['service'];require(isinstance(s,list) and len(s)==n);s=[integer(v,0,4096) for v in s];depot=integer(a['depot'],0,n-1);require(s[depot]==0);best=None
  def visit(mask,order,finish,travel,stops):
   nonlocal best
   if best is not None and travel>best[0]:return
   i=order[-1]
   if len(order)==n:
    arr=finish+m[i][depot];total=travel+m[i][depot]
    if arr>w[depot][1]:return
    z=(total,arr,order+[depot],stops+[[depot,arr,arr]])
    if best is None or z[:3]<best[:3]:best=z
    return
   for j in range(n):
    if mask&(1<<j):continue
    arr=finish+m[i][j];start=max(arr,w[j][0])
    if start>w[j][1]:continue
    visit(mask|(1<<j),order+[j],start+s[j],travel+m[i][j],stops+[[j,start,start+s[j]]])
  visit(1<<depot,[depot],w[depot][0],0,[[depot,w[depot][0],w[depot][0]]])
  return {'feasible':best is not None,'travel_time':best[0] if best else None,'return_time':best[1] if best else None,'tour':best[2] if best else [],'schedule':best[3] if best else []}
 if route=='graph.minimum_feedback_edges':
  fields(a,('nodes','edges'));n=integer(a['nodes'],1,14);edges=sorted({(integer(i,0,n-1),integer(j,0,n-1)) for i,j in rows(a['edges'],2,196)});incoming=[0]*n
  for i,j in edges:
   if i!=j:incoming[j]|=1<<i
  N=1<<n;dp=[0]*N;last=[-1]*N
  for mask in range(1,N):
   best=-1;r=mask
   while r:
    bit=r&-r;i=bit.bit_length()-1;r^=bit;v=dp[mask^bit]+(incoming[i]&(mask^bit)).bit_count()
    if v>best:best=v;last[mask]=i
   dp[mask]=best
  order=[];mask=N-1
  while mask:
   i=last[mask];order.append(i);mask^=1<<i
  order.reverse();pos={i:j for j,i in enumerate(order)};kept=[[i,j] for i,j in edges if pos[i]<pos[j]];removed=[[i,j] for i,j in edges if pos[i]>=pos[j]]
  return {'count':len(removed),'removed_edges':removed,'kept_edges':kept,'order':order}
 raise Refused('Unknown constraint operation')
def input_schema(route):
 I=lambda lo,hi:{'type':'integer','minimum':lo,'maximum':hi}
 A=lambda item,cap,minimum=0:{'type':'array','items':item,'maxItems':cap,'minItems':minimum}
 E=lambda width,cap,hi:A(A(I(0,hi),width,width),cap)
 if route=='optimize.maintenance_windows':p={'jobs':A(A(I(0,4096),3,3),8,1),'setup':A(A(I(0,4096),8,1),8,1)}
 elif route=='optimize.room_booking_assignment':p={'bookings':A(A(I(0,10000),3,3),8,1),'rooms':A(A(I(0,10000),3,3),5,1)}
 elif route=='optimize.delivery_time_windows':p={'travel':A(A(I(0,4096),9,2),9,2),'windows':A(A(I(0,4096),2,2),9,2),'service':A(I(0,4096),9,2),'depot':I(0,8)}
 else:p={'nodes':I(1,14),'edges':E(2,196,13)}
 return {'type':'object','properties':p,'required':list(p),'additionalProperties':False}
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,'Pocket P11 practical constraints X','local_compute',lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
