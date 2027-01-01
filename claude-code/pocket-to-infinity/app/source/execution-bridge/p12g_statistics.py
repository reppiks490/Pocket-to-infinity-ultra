"""Bounded statistical inference and time-series diagnostics on supplied data only."""
import math
from collections import Counter
from pocket_executor import Refused,fields,canonical
from p12_statistics import require,avg
from p12d_statistics import num,vec,integer,ranks
NAMES=frozenset(("stats.mann_kendall","stats.spearman_permutation_exact","stats.cochran_q","forecast.partial_autocorrelation"))
def compute(route,args,spec):
 a=fields(args,spec)
 if route=="stats.mann_kendall":
  x=vec(a["values"]);n=len(x);require(n>=3)
  ties=sum(t*(t-1)*(2*t+5) for t in Counter(x).values());var=(n*(n-1)*(2*n+5)-ties)/18
  require(var>0,"All values tied")
  s=sum((v>u)-(v<u) for j,v in enumerate(x) for u in x[:j]);z=(s-(1 if s>0 else -1 if s<0 else 0))/math.sqrt(var)
  r={"score":s,"variance":var,"z_continuity_corrected":z,"count":n}
 elif route=="stats.spearman_permutation_exact":
  x=vec(a["x"],8);y=vec(a["y"],8);n=len(x);require(n>=2 and len(y)==n)
  rx,_=ranks(x);ry,_=ranks(y);u=[int(2*t)-n-1 for t in rx];v=[int(2*t)-n-1 for t in ry];den=math.sqrt(sum(t*t for t in u)*sum(t*t for t in v));require(den>0,"Constant rank vector")
  dot=sum(i*j for i,j in zip(u,v));observed=abs(dot);total=math.factorial(n)
  # Each distinct tied-rank arrangement has product(tie!) labeled permutations.
  # Keep exact n! denominator; tally weighted leaves using incremental dot sums.
  counts=Counter(v);values=list(counts);left=[counts[t] for t in values]
  multiplicity=math.prod(math.factorial(c) for c in left);extreme=0
  def walk(i,d):
   nonlocal extreme
   if i==n:
    if abs(d)>=observed:extreme+=multiplicity
    return
   for j,t in enumerate(values):
    if left[j]:
     left[j]-=1;walk(i+1,d+u[i]*t);left[j]+=1
  walk(0,0)
  r={"rho":dot/den,"p_value":extreme/total,"permutations":total,"extreme":extreme,"count":n}
 elif route=="stats.cochran_q":
  m=a["blocks"];require(isinstance(m,list) and 2<=len(m)<=128);m=[vec(row,24) for row in m];n=len(m);k=len(m[0]);require(k>=3 and all(len(row)==k and all(v in (0,1) for v in row) for row in m))
  row_sums=[sum(row) for row in m];col_sums=[sum(col) for col in zip(*m)];total=sum(row_sums);den=k*total-sum(t*t for t in row_sums);require(den>0,"No informative paired blocks")
  r={"statistic":(k-1)*(k*sum(t*t for t in col_sums)-total*total)/den,"df":k-1,"blocks":n,"column_successes":col_sums}
 elif route=="forecast.partial_autocorrelation":
  x=vec(a["values"]);n=len(x);lag=integer(a["max_lag"],1,min(32,n-2));require(n>=3);m=avg(x);z=[t-m for t in x];c=[sum(z[i]*z[i-j] for i in range(j,n))/n for j in range(lag+1)];require(c[0]>0,"Constant series")
  # Normalize before Levinson-Durbin so degeneracy threshold is scale invariant.
  rho=[t/c[0] for t in c];err=1.;coeff=[];pac=[]
  for k in range(1,lag+1):
   require(err>1e-12,"Near-singular autocovariance");phi=(rho[k]-sum(coeff[j-1]*rho[k-j] for j in range(1,k)))/err
   require(abs(phi)<1,"Invalid autocovariance recursion")
   coeff=[coeff[j]-phi*coeff[k-2-j] for j in range(k-1)]+[phi];err*=1-phi*phi;pac.append(phi)
  r={"pacf":pac,"innovation_variance":err*c[0],"lag":lag,"count":n}
 else:raise Refused("Unknown statistical method")
 try:canonical(r)
 except (ValueError,OverflowError):raise Refused("Nonfinite result") from None
 return r
def input_schema(route,example):
 props={}
 for k,v in example.items():
  item={"type":"number","minimum":-1e12,"maximum":1e12}
  if k=="blocks":props[k]={"type":"array","minItems":2,"maxItems":128,"items":{"type":"array","minItems":3,"maxItems":24,"items":{"type":"integer","minimum":0,"maximum":1}}}
  elif isinstance(v,list):props[k]={"type":"array","minItems":2 if route=="stats.spearman_permutation_exact" else 3,"maxItems":8 if route=="stats.spearman_permutation_exact" else 256,"items":item}
  else:props[k]={"type":"integer","minimum":1,"maximum":32}
 return {"type":"object","properties":props,"required":list(example),"additionalProperties":False}
