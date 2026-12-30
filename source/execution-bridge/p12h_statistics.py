"""Bounded independent-sample and partial-association diagnostics, supplied data only."""
import math,statistics
from collections import Counter
from pocket_executor import Refused,fields,canonical
from p12_statistics import require,avg
from p12d_statistics import vec,ranks
NAMES=frozenset(('stats.ks_two_sample_exact','stats.kruskal_wallis','stats.brown_forsythe_k_group','stats.partial_correlation'))
def groups(a):
 g=a['groups'];require(isinstance(g,list) and 2<=len(g)<=12);g=[vec(x,64) for x in g];require(all(len(x)>=2 for x in g));return g
def compute(route,args,spec):
 a=fields(args,spec)
 if route=='stats.ks_two_sample_exact':
  x=vec(a['x'],25);y=vec(a['y'],25);n=len(x);m=len(y);require(len(set(x+y))==n+m,'Exact continuous null requires no pooled ties')
  i=j=d=0
  for _,z in sorted([(v,0) for v in x]+[(v,1) for v in y]):
   if z==0:i+=1
   else:j+=1
   d=max(d,abs(i*m-j*n))
  # Count paths staying strictly below the observed distance; complement is exact inclusive tail.
  dp=[[0]*(m+1) for _ in range(n+1)];dp[0][0]=1
  for i in range(n+1):
   for j in range(m+1):
    if i+j and abs(i*m-j*n)<d:dp[i][j]=(dp[i-1][j] if i else 0)+(dp[i][j-1] if j else 0)
  total=math.comb(n+m,n);extreme=total-dp[n][m];r={'distance':d/(n*m),'p_value':extreme/total,'extreme':extreme,'labelings':total,'n':n,'m':m}
 elif route=='stats.kruskal_wallis':
  g=groups(a);flat=sum(g,[]);n=len(flat);rank,_=ranks(flat);tie=1-sum(c**3-c for c in Counter(flat).values())/(n**3-n);require(tie>0,'All observations tied');i=0;t=0
  for row in g:t+=sum(rank[i:i+len(row)])**2/len(row);i+=len(row)
  r={'statistic':max(0,(12*t/(n*(n+1))-3*(n+1))/tie),'df':len(g)-1,'group_sizes':[len(x) for x in g],'tie_correction':tie}
 elif route=='stats.brown_forsythe_k_group':
  g=groups(a);z=[[abs(x-statistics.median(row)) for x in row] for row in g];scale=max(map(max,z));require(scale>0,'Zero spread');z=[[x/scale for x in row] for row in z];n=sum(map(len,z));k=len(z);means=list(map(avg,z));grand=avg(sum(z,[]));between=sum(len(row)*(m-grand)**2 for row,m in zip(z,means));within=sum((x-m)**2 for row,m in zip(z,means) for x in row);require(within>0,'Zero within-group deviation variance')
  r={'statistic':(between/(k-1))/(within/(n-k)),'df_between':k-1,'df_within':n-k,'group_sizes':[len(x) for x in g]}
 elif route=='stats.partial_correlation':
  x,y,z=[vec(a[k]) for k in ('x','y','control')];n=len(x);require(n>=4 and len(y)==len(z)==n)
  def normalize(v):
   m=avg(v);d=[t-m for t in v];s=max(map(abs,d));require(s>0,'Constant vector');d=[x/s for x in d];s=math.sqrt(sum(x*x for x in d));return [x/s for x in d]
  u,v,w=map(normalize,(x,y,z));dot=lambda a,b:sum(x*y for x,y in zip(a,b));ux=dot(u,w);vy=dot(v,w);r1=[x-ux*z for x,z in zip(u,w)];r2=[x-vy*z for x,z in zip(v,w)];n1=dot(r1,r1);n2=dot(r2,r2);require(n1>1e-12 and n2>1e-12,'Near-collinear control');r={'partial_r':max(-1,min(1,dot(r1,r2)/math.sqrt(n1*n2))),'count':n,'control_count':1}
 else:raise Refused('Unknown inference method')
 try:canonical(r)
 except (ValueError,OverflowError):raise Refused('Nonfinite result') from None
 return r
def input_schema(route,example):
 item={'type':'number','minimum':-1e12,'maximum':1e12};props={}
 for k in example:
  if k=='groups':props[k]={'type':'array','minItems':2,'maxItems':12,'items':{'type':'array','minItems':2,'maxItems':64,'items':item}}
  else:props[k]={'type':'array','minItems':1 if route=='stats.ks_two_sample_exact' else 4,'maxItems':25 if route=='stats.ks_two_sample_exact' else 256,'items':item}
 return {'type':'object','properties':props,'required':list(example),'additionalProperties':False}
