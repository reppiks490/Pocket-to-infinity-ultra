"""Bounded calibration and confidence-order diagnostics on user-supplied labels."""
import math
from pocket_executor import fields,canonical
from p12_statistics import require
from p12d_statistics import integer,vec
NAMES=frozenset(('stats.top_label_calibration','stats.classwise_calibration','stats.selective_risk_curve','stats.multiclass_ovr_auc'))
def data(a):
 k=integer(a['categories'],2,12);y=[integer(x,0,k-1) for x in vec(a['truth'],256)];p=a['probabilities'];require(isinstance(p,list) and len(p)==len(y));p=[vec(row,12) for row in p];require(all(len(r)==k and all(0<=v<=1 for v in r) and abs(sum(r)-1)<=1e-9 for r in p));return k,y,p
def bins(c,z,b):
 out=[]
 for i in range(b):
  v=[(x,t) for x,t in zip(c,z) if min(b-1,int(x*b))==i];n=len(v)
  out.append({'bin':i,'count':n,'mean_confidence':sum(x for x,_ in v)/n if n else None,'observed_frequency':sum(t for _,t in v)/n if n else None})
 e=sum(x['count']*abs(x['mean_confidence']-x['observed_frequency']) for x in out if x['count'])/len(c)
 return out,e
def compute(route,args,spec):
 a=fields(args,spec)
 if route=='stats.selective_risk_curve':
  c=vec(a['confidence'],256);z=[integer(x,0,1) for x in vec(a['correct'],256)];require(len(c)==len(z) and all(0<=v<=1 for v in c));n=len(c);groups={}
  for x,y in zip(c,z):g=groups.setdefault(x,[0,0]);g[0]+=1;g[1]+=1-y
  rows=[];seen=errors=0;area=0
  for threshold,(count,wrong) in sorted(groups.items(),reverse=True):
   seen+=count;errors+=wrong;risk=errors/seen;area+=count/n*risk;rows.append(dict(threshold=threshold,coverage=seen/n,risk=risk,retained=seen))
  r=dict(points=rows,grouped_aurc=area,items=n,assumption='Equal-confidence items retained together; right-endpoint grouped area is descriptive, not a recommended threshold')
 else:
  k,y,p=data(a);n=len(y)
  if route=='stats.top_label_calibration':
   b=integer(a['bins'],2,20);c=list(map(max,p));pred=[row.index(x) for row,x in zip(p,c)];z=[int(j==i) for i,j in zip(y,pred)];rows,e=bins(c,z,b);r=dict(bins=rows,ece=e,confidence=c,correct=z,items=n,assumption='Equal-width bins [lo,hi), last includes 1; ties choose lowest class code; ECE is sample- and bin-dependent')
  elif route=='stats.classwise_calibration':
   b=integer(a['bins'],2,20);rows=[]
   for j in range(k):
    x,e=bins([row[j] for row in p],[int(v==j) for v in y],b);rows.append(dict(category=j,support=y.count(j),bins=x,ece=e))
   r=dict(classes=rows,macro_ece=sum(x['ece'] for x in rows)/k,items=n,assumption='One-vs-rest probability calibration, equal-width bins; absent classes included with observed frequency zero')
  else:
   rows=[]
   for j in range(k):
    pos=[row[j] for row,v in zip(p,y) if v==j];neg=[row[j] for row,v in zip(p,y) if v!=j]
    # Pairwise U statistic with half-credit ties.
    score=sum((1 if a>b else .5 if a==b else 0) for a in pos for b in neg)/(len(pos)*len(neg)) if pos and neg else None
    rows.append(dict(category=j,support=len(pos),auc=score))
   valid=[x['auc'] for x in rows if x['auc'] is not None];r=dict(classes=rows,macro_auc=sum(valid)/len(valid) if valid else None,defined_classes=len(valid),items=n,assumption='One-vs-rest discrimination AUC, equal class weight; undefined absent or all-positive classes excluded; not calibration')
 canonical(r);return r
def input_schema(route,example):
 props={}
 for k in example:
  if k=='categories':props[k]={'type':'integer','minimum':2,'maximum':12}
  elif k=='bins':props[k]={'type':'integer','minimum':2,'maximum':20}
  elif k=='probabilities':props[k]={'type':'array','minItems':1,'maxItems':256,'items':{'type':'array','minItems':2,'maxItems':12,'items':{'type':'number','minimum':0,'maximum':1}}}
  else:
   item={'type':'number','minimum':0,'maximum':1} if k=='confidence' else {'type':'integer','minimum':0,'maximum':1 if k=='correct' else 11};props[k]={'type':'array','minItems':1,'maxItems':256,'items':item}
 return dict(type='object',properties=props,required=list(example),additionalProperties=False)
