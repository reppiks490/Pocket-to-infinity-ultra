"""Deterministic bounded validation of supplied observations; no external I/O."""
import math,bisect
from pocket_executor import Refused,fields,canonical
from p12_statistics import require,avg,quantile
NAMES=frozenset(('stats.roc_auc','stats.average_precision','stats.binary_log_loss','stats.beta_binomial','stats.ks_distance','stats.brown_forsythe','stats.bh_adjust','forecast.rolling_drift','forecast.rmsse'))
def compute(route,args,spec):
    raw=fields(args,spec);a={}
    def num(v):
        require(type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e12);return float(v)
    for k,s in spec.items():
        v=raw[k]
        if isinstance(s,list):
            require(isinstance(v,list) and 1<=len(v)<=256);a[k]=[num(z) for z in v]
        else:a[k]=num(v)
    def bound(k,lo,hi):
        n=a[k];require(lo<=n<=hi and int(n)==n);return int(n)
    if route in ('stats.roc_auc','stats.average_precision','stats.binary_log_loss'):
        y=a['actual'];p=a['predicted'];require(len(y)==len(p) and all(z in (0,1) for z in y))
        positives=int(sum(y));negatives=len(y)-positives
        if route=='stats.roc_auc':
            require(positives>0 and negatives>0,'ROC AUC requires both classes')
            x=[s for s,t in zip(p,y) if t==1];z=[s for s,t in zip(p,y) if t==0]
            u=sum((i>j)+.5*(i==j) for i in x for j in z);r=dict(auc=u/(positives*negatives),positives=positives,negatives=negatives)
        elif route=='stats.average_precision':
            require(positives>0,'Average precision requires positive labels')
            pairs=sorted(zip(p,y),reverse=True);tp=fp=0;k=0;ap=0.;thresholds=0
            while k<len(pairs):
                score=pairs[k][0];n0=tp
                while k<len(pairs) and pairs[k][0]==score:
                    tp+=int(pairs[k][1]);fp+=1-int(pairs[k][1]);k+=1
                ap+=(tp-n0)/positives*tp/(tp+fp);thresholds+=1
            r=dict(average_precision=ap,positives=positives,thresholds=thresholds)
        else:
            require(all(0<=z<=1 for z in p) and all((t==1 and z>0) or (t==0 and z<1) for t,z in zip(y,p)),'Impossible event or invalid probability')
            r=dict(log_loss=avg([-math.log(z) if t else -math.log1p(-z) for t,z in zip(y,p)]),count=len(y))
    elif route=='stats.beta_binomial':
        al=a['alpha'];be=a['beta'];require(.001<=al<=10000 and .001<=be<=10000)
        n=bound('trials',0,10000);k=bound('successes',0,n);m=bound('future_trials',0,256);al+=k;be+=n-k
        logs=[0.]
        for j in range(m):logs.append(logs[-1]+math.log(m-j)-math.log(j+1)+math.log(al+j)-math.log(be+m-j-1))
        high=max(logs);w=[math.exp(v-high) for v in logs];den=sum(w);s=al+be
        r=dict(posterior_alpha=al,posterior_beta=be,posterior_mean=al/s,posterior_variance=al*be/(s*s*(s+1)),predictive_pmf=[v/den for v in w])
    elif route=='stats.ks_distance':
        x=sorted(a['x']);y=sorted(a['y']);d=max(abs(bisect.bisect_right(x,v)/len(x)-bisect.bisect_right(y,v)/len(y)) for v in set(x+y));r=dict(distance=d,count_x=len(x),count_y=len(y))
    elif route=='stats.brown_forsythe':
        x=a['x'];y=a['y'];require(len(x)>=2 and len(y)>=2);x=[abs(z-quantile(x,.5)) for z in x];y=[abs(z-quantile(y,.5)) for z in y]
        mx=avg(x);my=avg(y);grand=avg(x+y);df=len(x)+len(y)-2;den=sum((v-mx)**2 for v in x)+sum((v-my)**2 for v in y);require(den>0,'Zero within-group deviation variance')
        r=dict(f=df*(len(x)*(mx-grand)**2+len(y)*(my-grand)**2)/den,df_num=1,df_den=df)
    elif route=='stats.bh_adjust':
        v=a['values'];require(all(0<=p<=1 for p in v));n=len(v);order=sorted(range(n),key=lambda i:v[i]);out=[0.]*n;prev=1.
        for rank in range(n,0,-1):
            j=order[rank-1];prev=min(prev,v[j]*n/rank);out[j]=prev
        r=dict(adjusted=out,count=n)
    elif route=='forecast.rolling_drift':
        v=a['values'];m=bound('min_train',2,len(v));h=bound('horizon',1,128);n=len(v)-h-m+1;require(n>=1)
        errors=[[v[t+i]-(v[t-1]+(i+1)*(v[t-1]-v[0])/(t-1)) for t in range(m,len(v)-h+1)] for i in range(h)]
        r=dict(origins=n,mae=[avg([abs(z) for z in e]) for e in errors],rmse=[math.sqrt(avg([z*z for z in e])) for e in errors])
    elif route=='forecast.rmsse':
        v=a['values'];y=a['actual'];p=a['predicted'];require(len(y)==len(p));period=bound('period',1,len(v)-1)
        scale=avg([(v[i]-v[i-period])**2 for i in range(period,len(v))]);require(scale>0,'Zero training scale')
        mse=avg([(z-t)**2 for z,t in zip(y,p)]);r=dict(rmsse=math.sqrt(mse/scale),mse=mse,scale=scale)
    else:raise Refused('Unknown P12c computation')
    try:canonical(r)
    except (ValueError,OverflowError):raise Refused('Nonfinite result') from None
    return r
def input_schema(route,example):
    props={}
    for k,v in example.items():
        if isinstance(v,list):
            item={'type':'number','minimum':-1e12,'maximum':1e12}
            if k=='actual' and route.startswith('stats.'):item={'type':'integer','minimum':0,'maximum':1}
            if (route=='stats.binary_log_loss' and k=='predicted') or route=='stats.bh_adjust':item={'type':'number','minimum':0,'maximum':1}
            props[k]={'type':'array','minItems':2 if route=='stats.brown_forsythe' else 1,'maxItems':256,'items':item}
        elif k in ('trials','successes','future_trials','min_train','horizon','period'):
            lo,hi={'trials':(0,10000),'successes':(0,10000),'future_trials':(0,256),'min_train':(2,256),'horizon':(1,128),'period':(1,255)}[k];props[k]={'type':'integer','minimum':lo,'maximum':hi}
        else:props[k]={'type':'number','minimum':.001,'maximum':10000}
    return {'type':'object','properties':props,'required':list(example),'additionalProperties':False}
