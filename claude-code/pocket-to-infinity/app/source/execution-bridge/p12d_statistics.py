"""Bounded statistical validation and time-series analysis of supplied data only."""
import math
from pocket_executor import Refused,fields,canonical
from p12_statistics import require,avg,quantile,rng
NAMES=frozenset(('stats.jackknife_variance','stats.block_bootstrap_mean_ci','stats.sign_test','stats.mcnemar_exact','stats.friedman','stats.cramers_v','stats.holm_adjust','forecast.interval_coverage','forecast.quantile_calibration','forecast.loss_difference_hac'))
def num(v):
 require(type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e12);return float(v)
def vec(v,n=256):
 require(isinstance(v,list) and 1<=len(v)<=n);return [num(x) for x in v]
def integer(v,lo,hi):
 v=num(v);require(lo<=v<=hi and int(v)==v);return int(v)
def matrix(v):
 require(isinstance(v,list) and 2<=len(v)<=128);m=[vec(row,24) for row in v];require(len(m[0])>=2 and all(len(row)==len(m[0]) for row in m));return m
def binomial_two_sided(a,b):
 n=a+b
 if n==0:return 1.
 p=2.0**(-n);total=p
 for i in range(1,min(a,b)+1):p*= (n-i+1)/i;total+=p
 return min(1.,2*total)
def ranks(v):
 order=sorted(range(len(v)),key=lambda i:v[i]);r=[0.]*len(v);ties=0;i=0
 while i<len(v):
  j=i+1
  while j<len(v) and v[order[j]]==v[order[i]]:j+=1
  for k in range(i,j):r[order[k]]=(i+1+j)/2
  ties+=(j-i)**3-(j-i);i=j
 return r,ties
def compute(route,args,spec):
 a=fields(args,spec)
 if route=='stats.jackknife_variance':
  v=vec(a['values']);n=len(v);require(n>=3)
  def variance(x):m=avg(x);return sum((u-m)**2 for u in x)/(len(x)-1)
  est=variance(v);leave=[variance(v[:i]+v[i+1:]) for i in range(n)];m=avg(leave)
  r={'variance':est,'bias_estimate':(n-1)*(m-est),'standard_error':math.sqrt((n-1)/n*sum((x-m)**2 for x in leave))}
 elif route=='stats.block_bootstrap_mean_ci':
  v=vec(a['values']);n=len(v);require(n>=2);b=integer(a['block_length'],1,n);k=integer(a['replicates'],100,2000);seed=integer(a['seed'],0,0xffffffff);alpha=num(a['alpha']);require(0<alpha<1);g=rng(seed);means=[]
  for _ in range(k):
   sample=[]
   while len(sample)<n:
    s=math.floor(next(g)*n);sample.extend(v[(s+i)%n] for i in range(min(b,n-len(sample))))
   means.append(avg(sample))
  r={'mean':avg(v),'lower':quantile(means,alpha/2),'upper':quantile(means,1-alpha/2),'replicates':k,'block_length':b}
 elif route in ('stats.sign_test','stats.mcnemar_exact'):
  x=vec(a['x']);y=vec(a['y']);require(len(x)==len(y))
  if route=='stats.mcnemar_exact':require(all(v in (0,1) for v in x+y),'Paired binary observations required')
  pos=sum(i>j for i,j in zip(x,y));neg=sum(i<j for i,j in zip(x,y))
  r={'positive':pos,'negative':neg,'ties':len(x)-pos-neg,'p_value':binomial_two_sided(pos,neg)}
 elif route=='stats.friedman':
  m=matrix(a['blocks']);n=len(m);k=len(m[0]);require(k>=3)
  rs=[0.]*k;t=0
  for row in m:
   ranks1,t1=ranks(row);rs=[x+y for x,y in zip(rs,ranks1)];t+=t1
  correction=1-t/(n*k*(k*k-1));require(correction>0,'All blocks tied')
  q=(12*sum(x*x for x in rs)/(n*k*(k+1))-3*n*(k+1))/correction
  r={'statistic':max(0.,q),'df':k-1,'blocks':n,'rank_sums':rs}
 elif route=='stats.cramers_v':
  m=matrix(a['counts']);require(all(v>=0 and int(v)==v for row in m for v in row));rr=[sum(row) for row in m];cc=[sum(col) for col in zip(*m)];n=sum(rr)
  require(min(rr)>0 and min(cc)>0,'Nonzero row and column totals required')
  q=sum((v-rr[i]*cc[j]/n)**2/(rr[i]*cc[j]/n) for i,row in enumerate(m) for j,v in enumerate(row))
  r={'v':math.sqrt(q/(n*min(len(rr)-1,len(cc)-1))),'chi_square':q,'df':(len(rr)-1)*(len(cc)-1),'total':n}
 elif route=='stats.holm_adjust':
  v=vec(a['values']);n=len(v);require(min(v)>=0 and max(v)<=1);order=sorted(range(n),key=lambda i:v[i]);out=[0.]*n;m=0.
  for j,i in enumerate(order):m=max(m,(n-j)*v[i]);out[i]=min(1.,m)
  r={'adjusted':out,'count':n}
 elif route=='forecast.interval_coverage':
  y=vec(a['actual']);lo=vec(a['lower']);hi=vec(a['upper']);require(len(y)==len(lo)==len(hi) and all(x<=z for x,z in zip(lo,hi)))
  below=sum(x<l for x,l in zip(y,lo));above=sum(x>u for x,u in zip(y,hi));n=len(y)
  r={'coverage':(n-below-above)/n,'below':below,'above':above,'count':n,'mean_width':avg([u-l for l,u in zip(lo,hi)])}
 elif route=='forecast.quantile_calibration':
  y=vec(a['actual']);p=vec(a['predicted']);q=num(a['quantile']);require(len(y)==len(p) and 0<q<1)
  below=sum(x<t for x,t in zip(y,p));ties=sum(x==t for x,t in zip(y,p));n=len(y)
  r={'empirical_below':below/n,'empirical_at_or_below':(below+ties)/n,'count':n,'target_quantile':q,'calibration_gap':(below+ties)/n-q}
 elif route=='forecast.loss_difference_hac':
  x=vec(a['loss_a']);y=vec(a['loss_b']);n=len(x);require(len(y)==n and n>=3 and min(x+y)>=0);lag=integer(a['lag'],0,min(32,n-1));d=[u-v for u,v in zip(x,y)];m=avg(d);z=[v-m for v in d]
  cov=lambda k:sum(z[j]*z[j-k] for j in range(k,n))/n
  var=cov(0)+2*sum((1-k/(lag+1))*cov(k) for k in range(1,lag+1));require(var>0,'Nonpositive HAC variance')
  se=math.sqrt(var/n);r={'mean_difference':m,'long_run_variance':var,'standard_error':se,'standardized_difference':m/se,'lag':lag,'count':n}
 else:raise Refused('Unknown statistical method')
 try:canonical(r)
 except (ValueError,OverflowError):raise Refused('Nonfinite result') from None
 return r
def input_schema(route,example):
 props={}
 for k,v in example.items():
  if isinstance(v,list):
   item={'type':'number','minimum':-1e12,'maximum':1e12}
   if k=='counts':item={'type':'integer','minimum':0,'maximum':1000000000000}
   if k in ('blocks','counts'):props[k]={'type':'array','minItems':2,'maxItems':128,'items':{'type':'array','minItems':3 if k=='blocks' else 2,'maxItems':24,'items':item}}
   else:
    if route=='stats.mcnemar_exact':item={'type':'integer','minimum':0,'maximum':1}
    if route=='stats.holm_adjust':item={'type':'number','minimum':0,'maximum':1}
    props[k]={'type':'array','minItems':1,'maxItems':256,'items':item}
  elif k in ('block_length','replicates','seed','lag'):
   lo,hi={'block_length':(1,256),'replicates':(100,2000),'seed':(0,4294967295),'lag':(0,32)}[k];props[k]={'type':'integer','minimum':lo,'maximum':hi}
  else:props[k]={'type':'number','exclusiveMinimum':0,'exclusiveMaximum':1}
 return {'type':'object','properties':props,'required':list(example),'additionalProperties':False}
