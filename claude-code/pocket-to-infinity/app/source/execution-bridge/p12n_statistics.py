"""Descriptive independent-group effect sizes and rank comparisons."""
import math
from pocket_executor import fields,canonical
from p12_statistics import require
from p12d_statistics import integer,vec
NAMES=frozenset(('stats.one_way_anova_effects','stats.hedges_g_summary','stats.glass_delta_summary','stats.cliffs_delta'))
def summary(v):
 require(isinstance(v,dict) and set(v)=={'n','mean','sample_variance'});n=integer(v['n'],2,256);m=v['mean'];s=v['sample_variance'];require(type(m) in (int,float) and math.isfinite(m) and abs(m)<=1e12 and type(s) in (int,float) and math.isfinite(s) and 0<=s<=4e24);return n,m,s
def correction(df):
 # Exact gamma ratio using recurrence at integer degrees of freedom.
 d=2 if df%2==0 else 3;j=1/math.sqrt(math.pi) if d==2 else math.sqrt(math.pi/6)
 while d<df:j*=d/(d-1)*math.sqrt(d/(d+2));d+=2
 return j
def compute(route,args,spec):
 a=fields(args,spec)
 if route=='stats.one_way_anova_effects':
  groups=a['groups'];require(isinstance(groups,list) and 2<=len(groups)<=12);groups=[vec(g,256) for g in groups];require(all(len(g)>=2 for g in groups));n=sum(map(len,groups));require(n<=1024);k=len(groups);offset=groups[0][0];xs=[[v-offset for v in g] for g in groups];means=[sum(g)/len(g) for g in xs];within=sum(sum((v-m)**2 for v in g) for g,m in zip(xs,means));grand=sum(len(g)*m for g,m in zip(xs,means))/n;between=sum(len(g)*(m-grand)**2 for g,m in zip(xs,means));total=within+between;require(total>0,'All group values are constant');dfb=k-1;dfw=n-k;msw=within/dfw;ss=[dict(n=len(g),mean=m+offset,sample_variance=sum((v-m)**2 for v in g)/(len(g)-1)) for g,m in zip(xs,means)]
  r=dict(groups=ss,items=n,df_between=dfb,df_within=dfw,ss_between=between,ss_within=within,f_statistic=(between/dfb)/msw if msw>0 else None,eta_squared=between/total,omega_squared=(between-dfb*msw)/(total+msw),assumption='Independent groups; descriptive one-way ANOVA effect sizes, omega squared may be negative; no p-value, equal-variance or causal claim')
 elif route in ('stats.hedges_g_summary','stats.glass_delta_summary'):
  nt,mt,vt=summary(a['treated']);nc,mc,vc=summary(a['control']);d=mt-mc
  if route=='stats.hedges_g_summary':
   df=nt+nc-2;sd=math.sqrt(((nt-1)*vt+(nc-1)*vc)/df);require(sd>0,'Pooled SD is zero');j=correction(df);r=dict(hedges_g=j*d/sd,cohen_d=d/sd,correction=j,df=df,assumption='Independent groups, pooled sample SD and exact small-sample gamma correction; sign treated minus control, no causal or significance claim')
  else:
   sd=math.sqrt(vc);require(sd>0,'Control SD is zero');r=dict(glass_delta=d/sd,control_sd=sd,assumption='Independent groups; standardizes treated minus control by control sample SD only; no causal or significance claim')
 else:
  x=vec(a['treated'],256);y=vec(a['control'],256);wins=sum(v>w for v in x for w in y);losses=sum(v<w for v in x for w in y);n=len(x)*len(y);r=dict(delta=(wins-losses)/n,wins=wins,losses=losses,ties=n-wins-losses,pairs=n,assumption='Independent groups; empirical pairwise ordinal dominance, ties count zero, sign treated minus control')
 try:canonical(r)
 except (ValueError,OverflowError):require(False,'Nonfinite effect statistic')
 return r
def input_schema(route,example):
 props={}
 for k in example:
  if route=='stats.one_way_anova_effects':props[k]={'type':'array','minItems':2,'maxItems':12,'items':{'type':'array','minItems':2,'maxItems':256,'items':{'type':'number','minimum':-1e12,'maximum':1e12}}}
  elif route=='stats.cliffs_delta':props[k]={'type':'array','minItems':1,'maxItems':256,'items':{'type':'number','minimum':-1e12,'maximum':1e12}}
  else:props[k]={'type':'object','required':['n','mean','sample_variance'],'additionalProperties':False,'properties':{'n':{'type':'integer','minimum':2,'maximum':256},'mean':{'type':'number','minimum':-1e12,'maximum':1e12},'sample_variance':{'type':'number','minimum':0,'maximum':4e24}}}
 return dict(type='object',properties=props,required=list(example),additionalProperties=False)
