"""Independent-study fixed/random pooling, heterogeneity and Fisher combination."""
import math
from pocket_executor import fields,canonical
from p12_statistics import require
NAMES=frozenset(('stats.meta_heterogeneity','stats.meta_fixed_effect','stats.meta_random_effect','stats.fisher_combined_p'))
Z={90:1.6448536269514722,95:1.959963984540054,99:2.5758293035489004}
def number(x,lo,hi):
 require(type(x) in (int,float) and math.isfinite(x) and lo<=x<=hi);return x
def vec(x,lo,hi,cap):
 require(isinstance(x,list) and 2<=len(x)<=cap);return [number(v,lo,hi) for v in x]
def pooled(x,w):
 sw=sum(w);origin=x[0];center=sum(v*(a-origin) for a,v in zip(x,w))/sw
 return origin+center,sw,origin,center
def compute(route,args,spec):
 a=fields(args,spec)
 if route=='stats.fisher_combined_p':
  p=vec(a['p_values'],1e-12,1,24);x=-sum(math.log(v) for v in p);term=series=1.
  for k in range(1,len(p)):term*=x/k;series+=term
  r=dict(statistic=2*x,df=2*len(p),combined_p=min(1.,math.exp(-x)*series),studies=len(p),assumption='Independent valid p-values under a joint null; no shared samples, direction, effect size or causal claim')
 else:
  x=vec(a['effects'],-1e12,1e12,64);s=vec(a['standard_errors'],1e-6,1e12,64);require(len(x)==len(s));n=len(x)
  tau=number(a['tau_squared'],0,1e26) if route=='stats.meta_random_effect' else 0
  w=[1/(v*v+tau) for v in s];m,sw,origin,center=pooled(x,w)
  if route=='stats.meta_heterogeneity':
   q=sum(v*((z-origin)-center)**2 for v,z in zip(w,x));df=n-1;c=2*sum(w[i]*w[j] for i in range(n) for j in range(i+1,n))/sw
   r=dict(q=q,df=df,i_squared=max(0.,1-df/q) if q>0 else 0.,tau_squared=max(0.,(q-df)/c),studies=n,assumption='Independent estimates on one common scale; Cochran Q, I-squared fraction and nonnegative DerSimonian-Laird between-study variance; descriptive, no causal claim')
  else:
   conf=a['confidence_percent'];require(type(conf) in (int,float) and conf in Z);se=math.sqrt(1/sw);z=Z[conf]
   r=dict(estimate=m,standard_error=se,ci_low=m-z*se,ci_high=m+z*se,confidence_percent=conf,studies=n,tau_squared=tau,assumption='Independent estimates on one common scale; normal approximation with supplied fixed between-study variance; does not account for uncertainty in tau or dependence' if route=='stats.meta_random_effect' else 'Independent estimates of a common effect on one scale, known standard errors and normal approximation; no causal claim')
 try:canonical(r)
 except (ValueError,OverflowError):require(False,'Nonfinite statistic')
 return r
def input_schema(route,example):
 def n(lo,hi):return {'type':'number','minimum':lo,'maximum':hi}
 def arr(lo,hi,cap):return {'type':'array','minItems':2,'maxItems':cap,'items':n(lo,hi)}
 props={}
 for k in example:
  props[k]={'effects':arr(-1e12,1e12,64),'standard_errors':arr(1e-6,1e12,64),'confidence_percent':{'type':'integer','enum':[90,95,99]},'tau_squared':n(0,1e26),'p_values':arr(1e-12,1,24)}[k]
 return dict(type='object',required=list(example),properties=props,additionalProperties=False)
