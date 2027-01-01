"""Bounded inference/forecast scoring of supplied data. No external I/O."""
import math
from pocket_executor import Refused,fields,canonical
from p12_statistics import require,avg
from p12d_statistics import num,vec,ranks
NAMES=frozenset(("stats.wilcoxon_signed_rank_exact","stats.runs_test_exact","stats.kaplan_meier","forecast.weighted_interval_score"))
def compute(route,args,spec):
 a=fields(args,spec)
 if route=="stats.wilcoxon_signed_rank_exact":
  x=vec(a["x"],40);y=vec(a["y"],40);require(len(x)==len(y))
  d=[u-v for u,v in zip(x,y) if u!=v];n=len(d)
  if n:
   rs,_=ranks(list(map(abs,d)));weights=[int(2*r) for r in rs];total=sum(weights);plus=sum(w for w,v in zip(weights,d) if v>0);m=min(plus,total-plus);ways=[0]*(total+1);ways[0]=1
   used=0
   for w in weights:
    for j in range(used,-1,-1):ways[j+w]+=ways[j]
    used+=w
   p=min(1.,2*sum(ways[:m+1])/2**n)
  else:total=plus=0;p=1.
  r={"positive_rank_sum":plus/2,"negative_rank_sum":(total-plus)/2,"statistic":min(plus,total-plus)/2,"nonzero_pairs":n,"zero_pairs":len(x)-n,"p_value":p}
 elif route=="stats.runs_test_exact":
  v=vec(a["sequence"],40);require(all(i in (0,1) for i in v));p=sum(v);n=len(v)-p;p=int(p);n=int(n);require(min(p,n)>0)
  runs=1+sum(x!=y for x,y in zip(v,v[1:]))
  def c(a,b):return math.comb(a,b) if 0<=b<=a else 0
  def count(r):
   k=r//2
   return 2*c(p-1,k-1)*c(n-1,k-1) if r%2==0 else c(p-1,k)*c(n-1,k-1)+c(p-1,k-1)*c(n-1,k)
  total=c(p+n,p);lo=sum(count(j) for j in range(1,runs+1));hi=sum(count(j) for j in range(runs,p+n+1))
  r={"runs":runs,"ones":p,"zeros":n,"expected_runs":1+2*p*n/(p+n),"p_value":min(1.,2*min(lo,hi)/total)}
 elif route=="stats.kaplan_meier":
  t=vec(a["times"]);e=vec(a["events"]);require(len(t)==len(e) and min(t)>=0 and all(x in (0,1) for x in e));risk=len(t);s=1.;g=0.;rows=[];numr=denr=1;median=None
  for tm in sorted(set(t)):
   d=sum(x==tm and y==1 for x,y in zip(t,e));c=sum(x==tm and y==0 for x,y in zip(t,e))
   numr*=risk-d;denr*=risk;s*=1-d/risk
   if median is None and 2*numr<=denr:median=tm
   if d and risk>d:g+=d/(risk*(risk-d))
   rows.append({"time":tm,"at_risk":risk,"events":d,"censored":c,"survival":s,"greenwood_se":s*math.sqrt(g) if s>0 else None});risk-=d+c
  r={"curve":rows,"median_survival":median,"count":len(t)}
 elif route=="forecast.weighted_interval_score":
  y=vec(a["actual"]);m=vec(a["median"]);alpha=vec(a["alphas"],8);require(len(y)==len(m) and all(0<x<1 for x in alpha) and all(x<z for x,z in zip(alpha,alpha[1:])))
  require(isinstance(a["lower"],list) and isinstance(a["upper"],list) and len(a["lower"])==len(a["upper"])==len(alpha));lo=[vec(x) for x in a["lower"]];hi=[vec(x) for x in a["upper"]];require(all(len(x)==len(y) for x in lo+hi))
  scores=[]
  for j,(v,med) in enumerate(zip(y,m)):
   require(all(lo[k][j]<=med<=hi[k][j] for k in range(len(alpha))) and all(lo[k][j]<=lo[k+1][j] and hi[k][j]>=hi[k+1][j] for k in range(len(alpha)-1)))
   # Evaluate weighted score directly to avoid alpha division overflow.
   scores.append((.5*abs(v-med)+sum(q/2*(hi[k][j]-lo[k][j])+max(0,lo[k][j]-v)+max(0,v-hi[k][j]) for k,q in enumerate(alpha)))/(len(alpha)+.5))
  r={"mean_score":avg(scores),"scores":scores,"count":len(y),"interval_levels":len(alpha)}
 else:raise Refused("Unknown statistical route")
 try:canonical(r)
 except (ValueError,OverflowError):raise Refused("Nonfinite result") from None
 return r
def input_schema(route,example):
 props={}
 for k in example:
  item={"type":"number","minimum":-1e12,"maximum":1e12}
  if k in ("events","sequence"):item={"type":"integer","minimum":0,"maximum":1}
  if k=="times":item["minimum"]=0
  if k=="alphas":item={"type":"number","exclusiveMinimum":0,"exclusiveMaximum":1}
  cap=40 if route in ("stats.wilcoxon_signed_rank_exact","stats.runs_test_exact") else 8 if k=="alphas" else 256
  if k in ("lower","upper"):props[k]={"type":"array","minItems":1,"maxItems":8,"items":{"type":"array","minItems":1,"maxItems":256,"items":item}}
  else:props[k]={"type":"array","minItems":1,"maxItems":cap,"items":item}
 return {"type":"object","properties":props,"required":list(example),"additionalProperties":False}
