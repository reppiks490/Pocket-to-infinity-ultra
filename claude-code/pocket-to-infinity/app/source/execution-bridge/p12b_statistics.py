"""Bounded deterministic statistics; no network, no trading decisions."""
import math
from pocket_executor import Refused,fields,canonical
from p12_statistics import require,avg
NAMES=frozenset(('stats.mann_whitney','stats.welch_t','stats.paired_t','stats.fisher_exact','stats.ljung_box','forecast.pinball','forecast.ensemble_crps','forecast.rolling_seasonal'))
def compute(route,args,spec):
    raw=fields(args,spec);a={}
    def num(v):
        require(type(v) in (float,int) and math.isfinite(v) and abs(v)<=1e12)
        return float(v)
    for k,s in spec.items():
        v=raw[k]
        if isinstance(s,list):
            require(isinstance(v,list) and 1<=len(v)<=256)
            a[k]=[num(z) for z in v]
        else:a[k]=num(v)
    def bound(k,lo,hi):
        n=a[k];require(lo<=n<=hi and int(n)==n);return int(n)
    def var(v):
        m=avg(v);return sum((z-m)**2 for z in v)/(len(v)-1)
    x=a.get('x');y=a.get('y');v=a.get('values')
    if route=='stats.mann_whitney':
        n=len(x)*len(y);u=sum((i>j)+.5*(i==j) for i in x for j in y);r=dict(u=u,probability=u/n,cliff_delta=2*u/n-1)
    elif route=='stats.welch_t':
        require(len(x)>=2 and len(y)>=2);s=var(x)/len(x);t=var(y)/len(y);require(s+t>0,'Undefined Welch statistic for zero variance')
        # Rescale degrees-of-freedom expression to avoid underflow.
        p=s/(s+t);q=t/(s+t)
        r=dict(t=(avg(x)-avg(y))/math.sqrt(s+t),df=1/(p*p/(len(x)-1)+q*q/(len(y)-1)))
    elif route=='stats.paired_t':
        require(len(x)==len(y)>=2);d=[i-j for i,j in zip(x,y)];s=var(d);require(s>0,'Undefined paired t for constant differences');r=dict(t=avg(d)/math.sqrt(s/len(d)),df=len(d)-1)
    elif route=='stats.fisher_exact':
        c=a['counts'];require(len(c)==4 and all(z>=0 and int(z)==z for z in c) and 0<sum(c)<=10000)
        w,x1,y1,z=map(int,c);n=w+x1+y1+z;r1=w+x1;c1=w+y1
        require(0<r1<n and 0<c1<n,'Degenerate fixed margins')
        lo=max(0,r1+c1-n);hi=min(r1,c1)
        # Relative hypergeometric mass in log space; normalize all feasible tables.
        logs=[0.]
        for k in range(lo,hi):logs.append(logs[-1]+math.log(c1-k)+math.log(r1-k)-math.log(k+1)-math.log(n-c1-r1+k+1))
        m=max(logs);weights=[math.exp(t-m) for t in logs];obs=logs[w-lo]
        p=sum(t for t,l in zip(weights,logs) if l<=obs+1e-10)/sum(weights)
        r=dict(p_value=min(1,p),odds_ratio=w*z/(x1*y1) if x1*y1 else None)
    elif route=='stats.ljung_box':
        n=len(v);h=bound('lags',1,min(n-1,64));m=avg(v);d=[z-m for z in v];den=sum(z*z for z in d);require(den>0,'Undefined autocorrelation for constant input')
        ac=[sum(d[t]*d[t-k] for t in range(k,n))/den for k in range(1,h+1)]
        r=dict(q=n*(n+2)*sum(z*z/(n-k) for k,z in enumerate(ac,1)),acf=ac,lags=h)
    elif route=='forecast.pinball':
        act=a['actual'];pred=a['predicted'];q=a['quantile'];require(len(act)==len(pred) and 0<q<1)
        r=dict(loss=avg([max(q*(z-t),(q-1)*(z-t)) for z,t in zip(act,pred)]),coverage=avg([z<=t for z,t in zip(act,pred)]),count=len(act))
    elif route=='forecast.ensemble_crps':
        z=a['observation'];s=sorted(v);n=len(s);err=avg([abs(t-z) for t in s]);spread=sum((2*i-n+1)*t for i,t in enumerate(s))/(n*n)
        r=dict(crps=max(0,err-spread),observation_error=err,spread_term=max(0,spread),members=n)
    elif route=='forecast.rolling_seasonal':
        m=bound('min_train',2,len(v));p=bound('period',1,m);h=bound('horizon',1,128);n=len(v)-h-m+1;require(n>=1)
        errs=[[v[t+i]-v[t-p+i%p] for t in range(m,len(v)-h+1)] for i in range(h)]
        r=dict(origins=n,mae=[avg([abs(e) for e in z]) for z in errs],rmse=[math.sqrt(avg([e*e for e in z])) for z in errs])
    else:raise Refused('Unknown P12b computation')
    try:canonical(r)
    except (ValueError,OverflowError):raise Refused('Non-finite result') from None
    return r
def input_schema(route,example):
    props={}
    for k,v in example.items():
        if isinstance(v,list):
            props[k]={'type':'array','minItems':2 if route in ('stats.welch_t','stats.paired_t') else 1,'maxItems':256,'items':{'type':'number','minimum':-1e12,'maximum':1e12}}
            if k=='counts':props[k]={'type':'array','minItems':4,'maxItems':4,'items':{'type':'integer','minimum':0,'maximum':10000}}
        elif k in ('lags','min_train','period','horizon'):props[k]={'type':'integer','minimum':2 if k=='min_train' else 1,'maximum':{'lags':64,'min_train':256,'period':256,'horizon':128}[k]}
        elif k=='quantile':props[k]={'type':'number','exclusiveMinimum':0,'exclusiveMaximum':1}
        else:props[k]={'type':'number','minimum':-1e12,'maximum':1e12}
    return {'type':'object','properties':props,'required':list(example),'additionalProperties':False}
