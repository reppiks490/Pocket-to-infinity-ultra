"""Bounded multiclass evaluation for supplied labelled samples, not validity claims."""
import math
from pocket_executor import fields,canonical
from p12_statistics import require
from p12d_statistics import integer,vec
NAMES=frozenset(('stats.multiclass_confusion','stats.multiclass_metrics','stats.multiclass_log_loss','stats.multiclass_brier'))
def labels(v,k):
 return [integer(x,0,k-1) for x in vec(v,256)]
def compute(route,args,spec):
 a=fields(args,spec)
 if route=='stats.multiclass_confusion':
  k=integer(a['categories'],2,12);y=labels(a['truth'],k);p=labels(a['predicted'],k);n=len(y);require(n==len(p));m=[[0]*k for _ in range(k)]
  for i,j in zip(y,p):m[i][j]+=1
  r=dict(confusion=m,items=n,categories=k,assumption='Rows are supplied truth, columns predictions; no claim labels are valid or representative')
 elif route=='stats.multiclass_metrics':
  m=a['confusion'];require(isinstance(m,list) and 2<=len(m)<=12);k=len(m);require(all(isinstance(row,list) and len(row)==k for row in m));m=[[integer(x,0,1000000) for x in row] for row in m];n=sum(map(sum,m));require(1<=n<=1000000);rs=list(map(sum,m));cs=[sum(row[j] for row in m) for j in range(k)];d=[m[i][i] for i in range(k)];t=sum(d)
  # Keep absent-class metrics undefined rather than rewarding missing labels.
  recall=[d[i]/rs[i] if rs[i] else None for i in range(k)];precision=[d[i]/cs[i] if cs[i] else None for i in range(k)];f1=[2*d[i]/(rs[i]+cs[i]) if rs[i]+cs[i] else None for i in range(k)];observed=[x for x in recall if x is not None];valid_f1=[x for x in f1 if x is not None]
  den=math.sqrt((n*n-sum(x*x for x in rs))*(n*n-sum(x*x for x in cs)));mcc=(n*t-sum(x*y for x,y in zip(rs,cs)))/den if den else None
  r=dict(accuracy=t/n,balanced_accuracy=sum(observed)/len(observed),macro_f1=sum(valid_f1)/len(valid_f1),mcc=mcc,precision=precision,recall=recall,f1=f1,support=rs,items=n,assumption='Balanced accuracy averages observed truth classes; macro F1 averages classes present in truth or predictions; undefined class metrics and MCC are null')
 else:
  k=integer(a['categories'],2,12);y=labels(a['truth'],k);p=a['probabilities'];require(isinstance(p,list) and len(p)==len(y));rows=[vec(row,12) for row in p];require(all(len(row)==k and all(0<=x<=1 for x in row) and abs(sum(row)-1)<=1e-9 for row in rows));n=len(y)
  if route=='stats.multiclass_log_loss':
   require(all(row[j]>0 for j,row in zip(y,rows)),'Zero probability for observed class gives infinite loss');r=dict(log_loss=-sum(math.log(row[j]) for j,row in zip(y,rows))/n,items=n,categories=k,assumption='Natural logarithm; exact zero assigned to observed class is refused rather than clipped')
  else:r=dict(brier=sum(sum((x-(i==j))**2 for i,x in enumerate(row)) for j,row in zip(y,rows))/n,items=n,categories=k,assumption='Unscaled multiclass squared probability error, range 0 to 2; lower is better on supplied labels only')
 canonical(r);return r
def input_schema(route,example):
 props={}
 for k in example:
  if k=='categories':props[k]={'type':'integer','minimum':2,'maximum':12}
  elif k in ('truth','predicted'):props[k]={'type':'array','minItems':1,'maxItems':256,'items':{'type':'integer','minimum':0,'maximum':11}}
  else:
   n=12 if k=='confusion' else 256;item={'type':'integer','minimum':0,'maximum':1000000} if k=='confusion' else {'type':'number','minimum':0,'maximum':1};props[k]={'type':'array','minItems':2 if k=='confusion' else 1,'maxItems':n,'items':{'type':'array','minItems':2,'maxItems':12,'items':item}}
 return dict(type='object',properties=props,required=list(example),additionalProperties=False)
