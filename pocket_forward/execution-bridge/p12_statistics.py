"""P12 bounded deterministic statistics and forecast evaluation (no external I/O)."""
import math
from pocket_executor import Refused, fields, canonical

NAMES = frozenset((
    "stats.robust_location", "stats.winsorized_mean", "stats.kendall_tau_b",
    "stats.theil_sen", "stats.bootstrap_mean_ci", "stats.permutation_mean",
    "stats.hodges_lehmann", "forecast.conformal_radius", "forecast.interval_score",
    "forecast.rolling_origin_naive", "forecast.mase", "forecast.damped_holt",
    "stats.cohen_d", "stats.binary_calibration",
))

def require(ok, msg="Invalid or degenerate statistical input"):
    if not ok:
        raise Refused(msg)

def avg(values):
    return sum(values) / len(values)

def quantile(values, p):
    s = sorted(values)
    b = p*(len(s)-1)
    i = math.floor(b)
    return s[i]+(b-i)*(s[min(i+1,len(s)-1)]-s[i])

def rng(seed):
    # Same unsigned 32-bit LCG and floor scaling in Python and JS, not cryptographic.
    while True:
        seed = (1664525*seed + 1013904223) & 0xffffffff
        yield seed/4294967296

def compute(route, args, spec):
    a = fields(args, spec)
    def numeric(n):
        require(type(n) in (float,int) and math.isfinite(n) and abs(n)<=1e12)
        return float(n)
    b={}
    for key, example in spec.items():
        v=a[key]
        if isinstance(example,list):
            require(isinstance(v,list) and 1<=len(v)<=256)
            b[key]=[numeric(n) for n in v]
        else:
            b[key]=numeric(v)
    a=b
    def bounded(k,lo,hi):
        n=a[k];require(lo<=n<=hi and int(n)==n)
        return int(n)
    def alpha():
        t=a["alpha"];require(0<t<1);return t
    def same(*arrays, minimum=1):
        require(len(arrays[0])>=minimum and all(len(x)==len(arrays[0]) for x in arrays))
    v=a.get("values");x=a.get("x");y=a.get("y");actual=a.get("actual");pred=a.get("predicted")
    if route=="stats.robust_location":
        med=quantile(v,.5);mad=quantile([abs(n-med) for n in v],.5)
        result=dict(median=med,mad=mad,scaled_mad=1.4826*mad,iqr=quantile(v,.75)-quantile(v,.25))
    elif route=="stats.winsorized_mean":
        f=a["fraction"];require(0<=f<.5);s=sorted(v);k=math.floor(len(v)*f);lo=s[k];hi=s[-1-k]
        result=dict(mean=avg([max(lo,min(hi,n)) for n in v]),tail_count=k,lower=lo,upper=hi)
    elif route=="stats.kendall_tau_b":
        same(x,y,minimum=2);c=d=tx=ty=0
        for i in range(len(x)):
            for j in range(i+1,len(x)):
                dx=x[j]-x[i];dy=y[j]-y[i]
                if not dx and not dy:continue
                if not dx:tx+=1
                elif not dy:ty+=1
                elif (dx>0)==(dy>0):c+=1
                else:d+=1
        denom=math.sqrt((c+d+tx)*(c+d+ty));require(denom>0,"Undefined tau for constant ranks")
        result=dict(tau=(c-d)/denom,concordant=c,discordant=d,x_only_ties=tx,y_only_ties=ty)
    elif route=="stats.theil_sen":
        same(x,y,minimum=2)
        slopes=[(y[j]-y[i])/(x[j]-x[i]) for i in range(len(x)) for j in range(i+1,len(x)) if x[j]!=x[i]]
        require(slopes,"No nonvertical point pairs");slope=quantile(slopes,.5)
        result=dict(slope=slope,intercept=quantile(y,.5)-slope*quantile(x,.5),nonvertical_pairs=len(slopes))
    elif route=="stats.bootstrap_mean_ci":
        require(len(v)>=2);q=alpha();n=bounded("replicates",100,2000);g=rng(bounded("seed",0,0xffffffff))
        means=[avg([v[math.floor(next(g)*len(v))] for _ in v]) for _ in range(n)]
        result=dict(mean=avg(v),lower=quantile(means,q/2),upper=quantile(means,1-q/2),replicates=n)
    elif route=="stats.permutation_mean":
        require(len(x)>=2 and len(y)>=2 and len(x)+len(y)<=256)
        n=bounded("replicates",100,2000);g=rng(bounded("seed",0,0xffffffff));d=avg(x)-avg(y);extreme=0;pool=x+y
        for _ in range(n):
            z=pool[:]
            for i in range(len(z)-1,0,-1):
                j=math.floor(next(g)*(i+1));z[i],z[j]=z[j],z[i]
            if abs(avg(z[:len(x)])-avg(z[len(x):]))+1e-12*max(1,abs(d))>=abs(d):extreme+=1
        result=dict(observed_difference=d,p_value=(extreme+1)/(n+1),extreme=extreme,replicates=n)
    elif route=="stats.hodges_lehmann":
        w=[(v[i]+v[j])/2 for i in range(len(v)) for j in range(i,len(v))]
        result=dict(pseudomedian=quantile(w,.5),walsh_pairs=len(w))
    elif route=="forecast.conformal_radius":
        same(actual,pred);n=len(actual);rank=math.ceil((n+1)*(1-alpha()))
        require(1<=rank<=n,"Calibration sample too small for requested coverage")
        result=dict(radius=sorted(abs(z-t) for z,t in zip(actual,pred))[rank-1],rank=rank,calibration_count=n)
    elif route=="forecast.interval_score":
        low=a["lower"];high=a["upper"];same(actual,low,high);q=alpha()
        require(all(l<=h for l,h in zip(low,high)),"Reversed prediction interval")
        widths=[h-l for l,h in zip(low,high)]
        scores=[w+2/q*(max(l-z,0)+max(z-h,0)) for z,l,h,w in zip(actual,low,high,widths)]
        result=dict(score=avg(scores),coverage=avg([l<=z<=h for z,l,h in zip(actual,low,high)]),mean_width=avg(widths),count=len(actual))
    elif route=="forecast.rolling_origin_naive":
        m=bounded("min_train",2,len(v));h=bounded("horizon",1,128);n=len(v)-h-m+1;require(n>=1)
        errs=[[v[t+i]-v[t-1] for t in range(m,len(v)-h+1)] for i in range(h)]
        result=dict(origins=n,mae=[avg([abs(e) for e in r]) for r in errs],rmse=[math.sqrt(avg([e*e for e in r])) for r in errs])
    elif route=="forecast.mase":
        same(actual,pred);p=bounded("period",1,len(v)-1)
        scale=avg([abs(v[i]-v[i-p]) for i in range(p,len(v))]);require(scale>0,"Undefined MASE for zero training error")
        mae=avg([abs(z-t) for z,t in zip(actual,pred)]);result=dict(mase=mae/scale,mae=mae,scale=scale)
    elif route=="forecast.damped_holt":
        require(len(v)>=2);h=bounded("horizon",1,128);a1=a["alpha"];beta=a["beta"];phi=a["phi"]
        require(0<a1<=1 and 0<=beta<=1 and 0<phi<=1)
        level,trend=v[0],v[1]-v[0]
        for z in v[1:]:
            old=level;level=a1*z+(1-a1)*(level+phi*trend);trend=beta*(level-old)+(1-beta)*phi*trend
        forecast=[];s=0
        for i in range(1,h+1):
            s+=phi**i;forecast.append(level+s*trend)
        result=dict(level=level,trend=trend,forecast=forecast)
    elif route=="stats.cohen_d":
        require(len(x)>=2 and len(y)>=2);mx=avg(x);my=avg(y)
        pooled=math.sqrt((sum((z-mx)**2 for z in x)+sum((z-my)**2 for z in y))/(len(x)+len(y)-2))
        require(pooled>0,"Undefined d for zero pooled variance");result=dict(effect=(mx-my)/pooled,pooled_sd=pooled,mean_difference=mx-my)
    elif route=="stats.binary_calibration":
        same(actual,pred);n=bounded("bins",2,32)
        require(all(z in (0,1) for z in actual) and all(0<=z<=1 for z in pred))
        bins=[[] for _ in range(n)]
        for z,p in zip(actual,pred):bins[min(n-1,math.floor(p*n))].append((z,p))
        result_bins=[];ece=0
        for b in bins:
            if not b:result_bins.append(dict(count=0,mean_predicted=None,observed_rate=None));continue
            r=avg([z for z,_ in b]);p=avg([p for _,p in b]);ece+=len(b)/len(actual)*abs(r-p)
            result_bins.append(dict(count=len(b),mean_predicted=p,observed_rate=r))
        result=dict(brier=avg([(z-p)**2 for z,p in zip(actual,pred)]),ece=ece,bins=result_bins)
    else: raise Refused("Unknown P12 computation")
    try:canonical(result)
    except (ValueError,OverflowError):raise Refused("Invalid or out-of-range result") from None
    return result

def input_schema(route, example):
    """JSON schema advertises route-level bounds; execution still checks cross-field constraints."""
    props={}
    for k,v in example.items():
        if isinstance(v,list):
            minimum=2 if (route in ("stats.kendall_tau_b","stats.theil_sen","stats.cohen_d","stats.permutation_mean","stats.bootstrap_mean_ci","forecast.damped_holt") and k in ("x","y","values")) else 1
            props[k]={"type":"array","minItems":minimum,"maxItems":256,"items":{"type":"number","minimum":-1e12,"maximum":1e12}}
            if route=="stats.binary_calibration":
                props[k]["items"]={"type":"integer" if k=="actual" else "number","minimum":0,"maximum":1}
        elif k in ("seed","replicates","horizon","min_train","period","bins"):
            limits={"seed":(0,4294967295),"replicates":(100,2000),"horizon":(1,128),"min_train":(2,256),"period":(1,255),"bins":(2,32)}
            lo,hi=limits[k];props[k]={"type":"integer","minimum":lo,"maximum":hi}
        elif k=="fraction":props[k]={"type":"number","minimum":0,"exclusiveMaximum":.5}
        elif k in ("alpha","phi"):props[k]={"type":"number","exclusiveMinimum":0,("maximum" if route=="forecast.damped_holt" else "exclusiveMaximum"):1}
        elif k=="beta":props[k]={"type":"number","minimum":0,"maximum":1}
        else:props[k]={"type":"number","minimum":-1e12,"maximum":1e12}
    return {"type":"object","properties":props,"required":list(example),"additionalProperties":False}
