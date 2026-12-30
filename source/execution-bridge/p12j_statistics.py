"""Bounded reviewer agreement metrics; agreement is not correctness or validity."""
import math
from pocket_executor import Refused,fields,canonical
from p12_statistics import require,avg
from p12d_statistics import vec,integer
NAMES=frozenset(('stats.cohen_kappa','stats.weighted_kappa','stats.fleiss_kappa','stats.icc_absolute_single'))
def matrix(v,maxrows=256,maxcols=12,maximum=1000000):
 require(isinstance(v,list) and 2<=len(v)<=maxrows);require(all(isinstance(x,list) and 2<=len(x)<=maxcols for x in v));k=len(v[0]);require(all(len(x)==k for x in v));return [[integer(x,0,maximum) for x in row] for row in v]
def compute(route,args,spec):
 a=fields(args,spec)
 if route=='stats.cohen_kappa':
  k=integer(a['categories'],2,12);x=vec(a['ratings_a']);y=vec(a['ratings_b']);n=len(x);require(n>=2 and len(y)==n);x=[integer(v,0,k-1) for v in x];y=[integer(v,0,k-1) for v in y];m=[[0]*k for _ in range(k)]
  for i,j in zip(x,y):m[i][j]+=1
  obs=sum(m[i][i] for i in range(k))/n;exp=sum(sum(m[i])*sum(row[i] for row in m) for i in range(k))/(n*n);require(1-exp>1e-12,'Undefined chance correction');r={'kappa':(obs-exp)/(1-exp),'observed_agreement':obs,'expected_agreement':exp,'confusion':m,'items':n,'categories':k,'assumption':'Two raters, paired complete nominal labels; agreement is not ground-truth accuracy'}
 elif route=='stats.weighted_kappa':
  m=matrix(a['confusion'],12,12);k=len(m);require(len(m[0])==k);n=sum(map(sum,m));require(2<=n<=1000000);mode=a['weighting'];require(mode in ('linear','quadratic'));power=1 if mode=='linear' else 2;rs=list(map(sum,m));cs=[sum(row[j] for row in m) for j in range(k)];w=lambda i,j:(abs(i-j)/(k-1))**power
  obs=sum(w(i,j)*m[i][j]/n for i in range(k) for j in range(k));exp=sum(w(i,j)*(rs[i]/n)*(cs[j]/n) for i in range(k) for j in range(k));require(exp>1e-12,'Undefined chance correction');r={'kappa':1-obs/exp,'observed_disagreement':obs,'expected_disagreement':exp,'weighting':mode,'items':n,'categories':k,'assumption':'Ordered equally spaced category codes; weighting measures disagreement, not correctness'}
 elif route=='stats.fleiss_kappa':
  m=matrix(a['counts'],256,12,64);n=len(m);k=len(m[0]);raters=sum(m[0]);require(2<=raters<=64 and all(sum(row)==raters for row in m));p=[sum(row[j] for row in m)/(n*raters) for j in range(k)];obs=sum(sum(v*(v-1) for v in row)/(raters*(raters-1)) for row in m)/n;exp=sum(v*v for v in p);require(1-exp>1e-12,'Undefined chance correction');r={'kappa':(obs-exp)/(1-exp),'observed_agreement':obs,'expected_agreement':exp,'items':n,'raters_per_item':raters,'categories':k,'assumption':'Equal complete rating counts per item, nominal labels; no rater identity or ground truth'}
 elif route=='stats.icc_absolute_single':
  raw=a['ratings'];require(isinstance(raw,list) and 2<=len(raw)<=128);m=[vec(row,24) for row in raw];n=len(m);k=len(m[0]);require(k>=2 and all(len(row)==k for row in m));g=avg(sum(m,[]));scale=max(abs(x-g) for row in m for x in row);require(scale>0,'Constant ratings');v=[[(x-g)/scale for x in row] for row in m];g=avg(sum(v,[]));rs=list(map(avg,v));cs=[avg([row[j] for row in v]) for j in range(k)];msr=k*sum((x-g)**2 for x in rs)/(n-1);msc=n*sum((x-g)**2 for x in cs)/(k-1);mse=sum((v[i][j]-rs[i]-cs[j]+g)**2 for i in range(n) for j in range(k))/((n-1)*(k-1));d=msr+(k-1)*mse+k*(msc-mse)/n;require(d>1e-12,'Undefined or near-degenerate ICC');r={'icc':(msr-mse)/d,'items':n,'raters':k,'model':'ICC(2,1) two-way random absolute agreement single measure','assumption':'Same complete set of raters for all items; descriptive ICC, no confidence interval or validity claim'}
 else:raise Refused('Unknown agreement metric')
 try:canonical(r)
 except (ValueError,OverflowError):raise Refused('Nonfinite result') from None
 return r
def input_schema(route,example):
 props={}
 for k in example:
  if k=='categories':props[k]={'type':'integer','minimum':2,'maximum':12}
  elif k=='weighting':props[k]={'type':'string','enum':['linear','quadratic']}
  elif k in ('ratings_a','ratings_b'):props[k]={'type':'array','minItems':2,'maxItems':256,'items':{'type':'integer','minimum':0,'maximum':11}}
  else:
   nr,nc,maxv=(12,12,1000000) if k=='confusion' else (256,12,64) if k=='counts' else (128,24,1e12);item={'type':'number','minimum':-1e12,'maximum':1e12} if k=='ratings' else {'type':'integer','minimum':0,'maximum':maxv};props[k]={'type':'array','minItems':2,'maxItems':nr,'items':{'type':'array','minItems':2,'maxItems':nc,'items':item}}
 return {'type':'object','properties':props,'required':list(example),'additionalProperties':False}
