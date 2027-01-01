"""Split conformal classification sets; finite-sample ranks and limitations."""
from pocket_executor import fields,canonical
from p12_statistics import require
from p12d_statistics import integer,vec
NAMES=frozenset(('stats.conformal_class_calibrate','stats.conformal_classwise_calibrate','stats.conformal_class_sets','stats.conformal_class_evaluate'))
def probabilities(v,k):
 require(isinstance(v,list) and 1<=len(v)<=256);p=[vec(row,12) for row in v];require(all(len(row)==k and all(0<=x<=1 for x in row) and abs(sum(row)-1)<=1e-9 for row in p));return p
def labels(v,k):return [integer(x,0,k-1) for x in vec(v,256)]
def threshold(scores,alpha):
 n=len(scores);rank=((n+1)*(10000-alpha)+9999)//10000
 return (sorted(scores)[rank-1] if rank<=n else 1,rank,rank>n)
def compute(route,args,spec):
 a=fields(args,spec);k=integer(a['categories'],2,12)
 if route in ('stats.conformal_class_calibrate','stats.conformal_classwise_calibrate'):
  y=labels(a['truth'],k);p=probabilities(a['probabilities'],k);n=len(y);require(len(p)==n);alpha=integer(a['alpha_basis_points'],1,9999);scores=[1-row[j] for j,row in zip(y,p)]
  if route=='stats.conformal_class_calibrate':
   t,rank,trivial=threshold(scores,alpha);r=dict(thresholds=[t]*k,rank=rank,items=n,trivial_full_set=trivial,alpha_basis_points=alpha,assumption='Marginal split conformal LAC: exchangeable held-out calibration and new examples, fixed previously trained predictor; no actual coverage guarantee without assumptions')
  else:
   rows=[]
   for j in range(k):
    x=[v for v,t in zip(scores,y) if t==j];t,rank,trivial=threshold(x,alpha);rows.append(dict(category=j,n=len(x),threshold=t,rank=rank,trivial_include_class=trivial))
   r=dict(thresholds=[x['threshold'] for x in rows],by_class=rows,items=n,alpha_basis_points=alpha,assumption='Class-conditional split conformal LAC under within-class exchangeability and fixed predictor; rare or absent class can be included trivially')
 elif route=='stats.conformal_class_sets':
  p=probabilities(a['probabilities'],k);t=vec(a['thresholds'],12);require(len(t)==k and all(0<=v<=1 for v in t));sets=[[j for j,x in enumerate(row) if 1-x<=t[j]] for row in p];n=len(sets);r=dict(sets=sets,items=n,categories=k,mean_size=sum(map(len,sets))/n,empty_sets=sum(not row for row in sets),assumption='Set uses inclusive score 1-probability <= corresponding supplied threshold; no coverage claim without independent calibration')
 else:
  y=labels(a['truth'],k);sets=a['sets'];n=len(y);require(isinstance(sets,list) and len(sets)==n);res=[]
  for row in sets:
   require(isinstance(row,list) and len(row)<=k);v=[integer(x,0,k-1) for x in row];require(len(set(v))==len(v),'Duplicate class in prediction set');res.append(v)
  hit=[j in row for j,row in zip(y,res)];rows=[]
  for j in range(k):
   count=y.count(j);covered=sum(ok for ok,v in zip(hit,y) if v==j);rows.append(dict(category=j,items=count,covered=covered,coverage=covered/count if count else None))
  r=dict(items=n,covered=sum(hit),coverage=sum(hit)/n,mean_size=sum(map(len,res))/n,empty_sets=sum(not row for row in res),by_class=rows,assumption='Empirical coverage on supplied labels; use untouched test set and independently verified label quality; no future performance conclusion')
 canonical(r);return r
def input_schema(route,example):
 props={}
 for name in example:
  if name=='categories':props[name]={'type':'integer','minimum':2,'maximum':12}
  elif name=='alpha_basis_points':props[name]={'type':'integer','minimum':1,'maximum':9999}
  elif name=='truth':props[name]={'type':'array','minItems':1,'maxItems':256,'items':{'type':'integer','minimum':0,'maximum':11}}
  elif name=='thresholds':props[name]={'type':'array','minItems':2,'maxItems':12,'items':{'type':'number','minimum':0,'maximum':1}}
  else:
   item={'type':'number','minimum':0,'maximum':1} if name=='probabilities' else {'type':'integer','minimum':0,'maximum':11};props[name]={'type':'array','minItems':1,'maxItems':256,'items':{'type':'array','minItems':2 if name=='probabilities' else 0,'maxItems':12,'items':item}}
 return dict(type='object',properties=props,required=list(example),additionalProperties=False)
