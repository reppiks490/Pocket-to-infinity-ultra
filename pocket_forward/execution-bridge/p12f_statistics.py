"""Bounded exact intervals and diagnostic scores for supplied data only."""
import math
from pocket_executor import Refused,fields,canonical
from p12_statistics import require,avg
from p12d_statistics import num,vec,integer
NAMES=frozenset(("stats.clopper_pearson","stats.logrank_two_sample","forecast.brier_decomposition","forecast.ensemble_rank_histogram"))
def compute(route,args,spec):
 a=fields(args,spec)
 if route=="stats.clopper_pearson":
  n=integer(a["trials"],1,256);k=integer(a["successes"],0,n);alpha=num(a["alpha"]);require(1e-6<=alpha<=.5)
  # Stable binomial tail sum on logs; direct tail avoids subtractive loss.
  logs=[math.log(math.comb(n,j)) for j in range(n+1)]
  def tail(p,lo,hi):
   return sum(math.exp(logs[j]+j*math.log(p)+(n-j)*math.log1p(-p)) for j in range(lo,hi+1))
  def invert(lo,hi,increasing):
   l=0.;r=1.
   for _ in range(60):
    mid=(l+r)/2
    if mid in (l,r):break
    if (tail(mid,lo,hi)<alpha/2)==increasing:l=mid
    else:r=mid
   return (l+r)/2
  lower=0. if k==0 else invert(k,n,True)
  upper=1. if k==n else invert(0,k,False)
  r={"estimate":k/n,"lower":lower,"upper":upper,"confidence":1-alpha,"trials":n,"successes":k}
 elif route=="stats.logrank_two_sample":
  t=vec(a["times"]);e=vec(a["events"]);g=vec(a["groups"]);require(len(t)==len(e)==len(g) and min(t)>=0 and all(x in (0,1) for x in e+g) and set(g)=={0.,1.})
  observed=expected=variance=0.
  for tm in sorted({x for x,y in zip(t,e) if y}):
   n=sum(x>=tm for x in t);n1=sum(x>=tm and z==1 for x,z in zip(t,g));d=sum(x==tm and y==1 for x,y in zip(t,e));d1=sum(x==tm and y==1 and z==1 for x,y,z in zip(t,e,g))
   observed+=d1;expected+=d*n1/n
   if n>1:variance+=d*(n-d)*n1*(n-n1)/(n*n*(n-1))
  require(variance>0,"No informative event risk sets")
  r={"observed_group1":observed,"expected_group1":expected,"variance":variance,"statistic":(observed-expected)**2/variance,"df":1,"count":len(t)}
 elif route=="forecast.brier_decomposition":
  y=vec(a["actual"]);p=vec(a["probabilities"]);n=len(y);require(len(p)==n and all(x in (0,1) for x in y) and all(0<=x<=1 for x in p))
  bins={}
  for v,q in zip(y,p):bins.setdefault(q,[]).append(v)
  base=avg(y);reliability=resolution=0.;groups=[]
  for q,vals in sorted(bins.items()):
   count=len(vals);o=avg(vals);reliability+=count/n*(q-o)**2;resolution+=count/n*(o-base)**2;groups.append({"probability":q,"count":count,"observed_rate":o})
  uncertainty=base*(1-base);brier=avg([(v-q)**2 for v,q in zip(y,p)])
  r={"brier":brier,"reliability":reliability,"resolution":resolution,"uncertainty":uncertainty,"base_rate":base,"groups":groups,"count":n}
 elif route=="forecast.ensemble_rank_histogram":
  y=vec(a["actual"]);m=a["ensemble"];require(isinstance(m,list) and len(m)==len(y));rows=[vec(v,32) for v in m];k=len(rows[0]);require(k>=2 and all(len(v)==k for v in rows));counts=[0.]*(k+1);ties=0
  for target,row in zip(y,rows):
   lo=sum(v<target for v in row);eq=sum(v==target for v in row);ties+=eq>0
   for j in range(lo,lo+eq+1):counts[j]+=1/(eq+1)
  expected=len(y)/(k+1)
  r={"rank_counts":counts,"expected_per_rank":expected,"count":len(y),"ensemble_size":k,"tied_cases":ties,"chi_square_descriptive":sum((c-expected)**2/expected for c in counts)}
 else:raise Refused("Unknown statistical method")
 try:canonical(r)
 except (ValueError,OverflowError):raise Refused("Nonfinite result") from None
 return r
def input_schema(route,example):
 props={}
 for k,v in example.items():
  item={"type":"number","minimum":-1e12,"maximum":1e12}
  if k in ("events","groups") or k=="actual" and route=="forecast.brier_decomposition":item={"type":"integer","minimum":0,"maximum":1}
  elif k=="times":item["minimum"]=0
  elif k=="probabilities":item={"type":"number","minimum":0,"maximum":1}
  if k=="ensemble":props[k]={"type":"array","minItems":1,"maxItems":256,"items":{"type":"array","minItems":2,"maxItems":32,"items":item}}
  elif isinstance(v,list):props[k]={"type":"array","minItems":1,"maxItems":256,"items":item}
  elif k=="alpha":props[k]={"type":"number","minimum":1e-6,"maximum":.5}
  else:props[k]={"type":"integer","minimum":1 if k=="trials" else 0,"maximum":256}
 return {"type":"object","properties":props,"required":list(example),"additionalProperties":False}
