"""Bounded discrete workforce and inventory planning; supplied abstract inputs only."""
from math import prod
from collections import deque
from pocket_executor import Route,Refused,fields
from p11_graph import integer,require
DESCRIPTIONS={
 "optimize.staffing_pattern_cover":"Exact minimum-cost choice of one preapproved staffing pattern per worker to cover supplied per-slot headcount demand; bounded local planning.",
 "optimize.inventory_lot_plan":"Exact bounded multi-period stock replenishment plan with deterministic demand, capacity, setup, unit and holding costs; no orders or purchases."
}
def lst(v,lo,hi):
 require(type(v)is list and lo<=len(v)<=hi);return v
def ints(v,lo,hi,low,high):return [integer(x,low,high) for x in lst(v,lo,hi)]
def staffing(a):
 fields(a,("demand","workers"));d=ints(a["demand"],1,8,0,4);m=len(d);workers=[]
 for raw in lst(a["workers"],1,12):
  patterns=[]
  for p in lst(raw,1,8):
   fields(p,("coverage","cost"));patterns.append((ints(p["coverage"],m,m,0,1),integer(p["cost"],0,1000000)))
  workers.append(patterns)
 states=prod(x+1 for x in d);require(states<=8192 and states*sum(map(len,workers))<=500000,"Staffing state-space bound exceeded")
 dp={(0,)*m:(0,())}
 for patterns in workers:
  nxt={}
  for cover,(cost,selection) in dp.items():
   for j,(coverage,price) in enumerate(patterns):
    key=tuple(min(d[i],cover[i]+coverage[i]) for i in range(m));candidate=(cost+price,selection+(j,))
    if key not in nxt or candidate<nxt[key]:nxt[key]=candidate
  dp=nxt
 target=dp.get(tuple(d))
 if target is None:return {"feasible":False,"total_cost":None,"assignments":[],"coverage":[],"scope":"EXACT_SUPPLIED_PATTERN_SET"}
 cost,choices=target;coverage=[0]*m;assign=[]
 for i,j in enumerate(choices):
  c,p=workers[i][j];coverage=[x+y for x,y in zip(coverage,c)];assign.append({"worker":i,"pattern":j,"cost":p})
 return {"feasible":True,"total_cost":cost,"assignments":assign,"coverage":coverage,"scope":"EXACT_SUPPLIED_PATTERN_SET"}
def inventory(a):
 fields(a,("demand","initial_stock","max_stock","terminal_stock","order_capacity","unit_cost","setup_cost","holding_cost"))
 demand=ints(a["demand"],1,24,0,100);n=len(demand);cap=integer(a["max_stock"],0,100);initial=integer(a["initial_stock"],0,cap);terminal=integer(a["terminal_stock"],0,cap)
 order_cap=ints(a["order_capacity"],n,n,0,100);unit=ints(a["unit_cost"],n,n,0,1000000);setup=ints(a["setup_cost"],n,n,0,1000000);holding=ints(a["holding_cost"],n,n,0,1000000)
 dp={initial:(0,())}
 for t,need in enumerate(demand):
  nxt={}
  # A positive order has linear cost in previous stock. Keep the exact
  # minimum adjusted cost (then lexicographically smallest prefix) in
  # the sliding interval; zero orders have a different setup cost.
  window=deque()
  for i in range(max(0,need-order_cap[t]),max(0,need-1)):
   if i in dp:
    cost,orders=dp[i];key=(cost-i*unit[t],orders)
    while window and key<=window[-1][1]:window.pop()
    window.append((i,key))
  for end in range(cap-need+1):
   y=end+need
   lo=max(0,y-order_cap[t]); hi=y-1
   if hi>=0 and hi in dp:
    cost,orders=dp[hi];key=(cost-hi*unit[t],orders)
    while window and key<=window[-1][1]:window.pop()
    window.append((hi,key))
   while window and window[0][0]<lo:window.popleft()
   if y in dp:
    cost,orders=dp[y];nxt[end]=(cost+end*holding[t],orders+(0,))
   if window:
    i,(adjusted,orders)=window[0]
    candidate=(adjusted+y*unit[t]+setup[t]+end*holding[t],orders+(y-i,))
    if end not in nxt or candidate<nxt[end]:nxt[end]=candidate
  dp=nxt
 target=dp.get(terminal)
 if target is None:return {"feasible":False,"total_cost":None,"schedule":[],"scope":"DETERMINISTIC_SUPPLIED_INVENTORY"}
 cost,orders=target;stock=initial;out=[]
 for t,q in enumerate(orders):
  end=stock+q-demand[t];uc=q*unit[t];sc=setup[t] if q else 0;hc=end*holding[t]
  out.append({"period":t,"starting_stock":stock,"order":q,"demand":demand[t],"ending_stock":end,"unit_cost":uc,"setup_cost":sc,"holding_cost":hc});stock=end
 return {"feasible":True,"total_cost":cost,"schedule":out,"scope":"DETERMINISTIC_SUPPLIED_INVENTORY"}
def compute(route,a):
 if route=="optimize.staffing_pattern_cover":return staffing(a)
 if route=="optimize.inventory_lot_plan":return inventory(a)
 raise Refused("Unknown operations route")
def input_schema(route):
 I=lambda l,h:{"type":"integer","minimum":l,"maximum":h}
 A=lambda v,l,h:{"type":"array","items":v,"minItems":l,"maxItems":h}
 if route=="optimize.staffing_pattern_cover":
  pat={"type":"object","properties":{"coverage":A(I(0,1),1,8),"cost":I(0,1000000)},"required":["coverage","cost"],"additionalProperties":False}
  p={"demand":A(I(0,4),1,8),"workers":A(A(pat,1,8),1,12)}
 else:
  p={"demand":A(I(0,100),1,24),"initial_stock":I(0,100),"max_stock":I(0,100),"terminal_stock":I(0,100),"order_capacity":A(I(0,100),1,24),"unit_cost":A(I(0,1000000),1,24),"setup_cost":A(I(0,1000000),1,24),"holding_cost":A(I(0,1000000),1,24)}
 return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,"Pocket P11 practical operations XI","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
