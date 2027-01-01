"""Exact bounded abstract workstream allocation and ordered consolidation planning."""
from math import prod
from pocket_executor import Route,Refused,fields
from p11_graph import integer,require
DESCRIPTIONS={
 "optimize.workstream_option_plan":"Exact maximum benefit choice of one supplied option per workstream under up to three independent resource capacity bounds.",
 "optimize.ordered_batch_plan":"Exact minimum handling and waiting cost consolidation of ordered supplied items with capacity, readiness and deadline bounds; no dispatch."
}
def lst(v,l,h):require(type(v)is list and l<=len(v)<=h);return v
def ints(v,l,h,lo,hi):return [integer(x,lo,hi)for x in lst(v,l,h)]
def workstreams(a):
 fields(a,("capacities","groups"));caps=ints(a["capacities"],1,3,0,100);m=len(caps);groups=[]
 for raw in lst(a["groups"],1,20):
  options=[]
  for rec in lst(raw,1,12):
   fields(rec,("usage","benefit"));options.append((ints(rec["usage"],m,m,0,100),integer(rec["benefit"],0,1000000)))
  groups.append(options)
 states=prod(x+1 for x in caps);require(states<=20000 and states*sum(map(len,groups))<=500000,"Workstream state-space bound exceeded")
 dp={(0,)*m:(0,())}
 for options in groups:
  nxt={}
  for used,(benefit,choices) in dp.items():
   for j,(usage,value) in enumerate(options):
    key=tuple(x+y for x,y in zip(used,usage))
    if any(x>y for x,y in zip(key,caps)):continue
    candidate=(benefit+value,choices+(j,));old=nxt.get(key)
    if old is None or candidate[0]>old[0] or candidate[0]==old[0] and candidate[1]<old[1]:nxt[key]=candidate
  dp=nxt
 if not dp:return {"feasible":False,"total_benefit":None,"selection":[],"used_resources":[],"remaining_resources":[],"scope":"EXACT_SUPPLIED_OPTION_SET"}
 used,(benefit,choices)=min(dp.items(),key=lambda x:(-x[1][0],x[1][1]))
 selection=[{"workstream":i,"option":j,"benefit":groups[i][j][1]}for i,j in enumerate(choices)]
 return {"feasible":True,"total_benefit":benefit,"selection":selection,"used_resources":list(used),"remaining_resources":[x-y for x,y in zip(caps,used)],"scope":"EXACT_SUPPLIED_OPTION_SET"}
def batching(a):
 fields(a,("items","capacity","setup_cost"));cap=integer(a["capacity"],1,10000);setup=integer(a["setup_cost"],0,1000000);items=[]
 for r in lst(a["items"],1,200):
  fields(r,("weight","ready","due","wait_cost"));w=integer(r["weight"],1,1000);ready=integer(r["ready"],0,10000);due=integer(r["due"],0,10000);cost=integer(r["wait_cost"],0,1000000)
  require(ready<=due and (not items or items[-1][1]<=ready),"Items must have nondecreasing readiness and valid deadlines");items.append((w,ready,due,cost))
 n=len(items);dp={0:(0,0,())}
 # Each batch dispatches at last readiness; nonnegative waiting costs make that earliest time optimal.
 for i in range(n):
  if i not in dp:continue
  cost,count,cuts=dp[i];weight=0;min_due=10000;rate=0;weighted_ready=0
  for j in range(i,n):
   w,ready,due,wait=items[j];weight+=w;min_due=min(min_due,due);rate+=wait;weighted_ready+=ready*wait
   if weight>cap or ready>min_due:break
   price=setup+ready*rate-weighted_ready;candidate=(cost+price,count+1,cuts+(j+1,))
   if j+1 not in dp or candidate<dp[j+1]:dp[j+1]=candidate
 if n not in dp:return {"feasible":False,"total_cost":None,"batches":[],"scope":"ORDERED_SUPPLIED_ITEM_PLAN"}
 cost,count,cuts=dp[n];start=0;out=[]
 for end in cuts:
  dispatch=items[end-1][1];group=items[start:end]
  wait=sum((dispatch-r[1])*r[3] for r in group)
  out.append({"start_index":start,"end_exclusive":end,"dispatch_time":dispatch,"total_weight":sum(r[0]for r in group),"setup_cost":setup,"waiting_cost":wait,"batch_cost":setup+wait});start=end
 return {"feasible":True,"total_cost":cost,"batches":out,"scope":"ORDERED_SUPPLIED_ITEM_PLAN"}
def compute(route,a):
 if route=="optimize.workstream_option_plan":return workstreams(a)
 if route=="optimize.ordered_batch_plan":return batching(a)
 raise Refused("Unknown operations route")
def input_schema(route):
 I=lambda l,h:{"type":"integer","minimum":l,"maximum":h}
 A=lambda v,l,h:{"type":"array","items":v,"minItems":l,"maxItems":h}
 def obj(p):return {"type":"object","properties":p,"required":list(p),"additionalProperties":False}
 if route=="optimize.workstream_option_plan":
  p={"capacities":A(I(0,100),1,3),"groups":A(A(obj({"usage":A(I(0,100),1,3),"benefit":I(0,1000000)}),1,12),1,20)}
 else:p={"items":A(obj({"weight":I(1,1000),"ready":I(0,10000),"due":I(0,10000),"wait_cost":I(0,1000000)}),1,200),"capacity":I(1,10000),"setup_cost":I(0,1000000)}
 return obj(p)
def routes():
 def validate(n,a):compute(n,a);return a
 return {n:Route(d,"Pocket P11 practical operations XII","local_compute",lambda a,http,n=n:compute(n,a),lambda a,n=n:validate(n,a),input_schema=input_schema(n)) for n,d in DESCRIPTIONS.items()}
