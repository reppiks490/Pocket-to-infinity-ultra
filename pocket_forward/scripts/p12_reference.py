"""Generate independent P12 test references. Requires preinstalled NumPy, SciPy only for fixture generation."""
import json, math
from pathlib import Path
from itertools import combinations_with_replacement, combinations
import numpy as np
from scipy import stats
from scipy.stats.mstats import winsorize

out=[]; rng=np.random.default_rng(1206)
def add(route,args,expected):
    out.append(dict(route=route,args=args,expected=expected))
def lcg(seed,n):
    a=np.empty(n,dtype=np.uint64);v=seed
    for i in range(n):
        v=(1664525*v+1013904223)%2**32;a[i]=v
    return a.astype(float)/2**32
for j in range(6):
    arr=rng.integers(-20,30,9+j).astype(float); v=arr.tolist();f=.2
    add("stats.robust_location",{"values":v},{"median":np.median(arr),"mad":stats.median_abs_deviation(arr),"scaled_mad":stats.median_abs_deviation(arr)*1.4826,"iqr":stats.iqr(arr)})
    z=winsorize(arr,limits=(f,f)); add("stats.winsorized_mean",{"values":v,"fraction":f},{"mean":z.mean(),"tail_count":int(len(v)*f),"lower":z.min(),"upper":z.max()})
    x=rng.integers(0,6,len(v));y=rng.integers(0,7,len(v));p=np.array(list(combinations(range(len(v)),2)));sx=np.sign(x[p[:,1]]-x[p[:,0]]);sy=np.sign(y[p[:,1]]-y[p[:,0]])
    add("stats.kendall_tau_b",{"x":x.tolist(),"y":y.tolist()},{"tau":stats.kendalltau(x,y).statistic,"concordant":int(np.sum(sx*sy==1)),"discordant":int(np.sum(sx*sy==-1)),"x_only_ties":int(np.sum((sx==0)&(sy!=0))),"y_only_ties":int(np.sum((sy==0)&(sx!=0)))})
    z=stats.theilslopes(y,x,method="separate");add("stats.theil_sen",{"x":x.tolist(),"y":y.tolist()},{"slope":z.slope,"intercept":z.intercept,"nonvertical_pairs":int(np.sum(sx!=0))})
    R=100+j;seed=10+j;alpha=.15
    boot=arr[np.floor(lcg(seed,R*len(v)).reshape(R,len(v))*len(v)).astype(int)].mean(axis=1)
    add("stats.bootstrap_mean_ci",dict(values=v,alpha=alpha,replicates=R,seed=seed),dict(mean=arr.mean(),lower=np.quantile(boot,alpha/2),upper=np.quantile(boot,1-alpha/2),replicates=R))
    first=arr[:4];second=arr[4:];delta=first.mean()-second.mean();random=iter(lcg(seed,R*(len(v)-1)));extreme=0
    for _ in range(R):
        indices=np.arange(len(v))
        for i in range(len(v)-1,0,-1):
            k=int(next(random)*(i+1));indices[[i,k]]=indices[[k,i]]
        z=arr[indices]
        extreme+=int(abs(z[:len(first)].mean()-z[len(first):].mean())+1e-12*max(1,abs(delta))>=abs(delta))
    add("stats.permutation_mean",dict(x=first.tolist(),y=second.tolist(),replicates=R,seed=seed),dict(observed_difference=delta,p_value=(extreme+1)/(R+1),extreme=extreme,replicates=R))
    ws=np.array([np.mean(pair) for pair in combinations_with_replacement(arr,2)]);add("stats.hodges_lehmann",{"values":v},{"pseudomedian":np.median(ws),"walsh_pairs":len(ws)})
    true=arr;pred=arr+rng.normal(0,2,len(v));n=len(v);rank=math.ceil((n+1)*(1-alpha));score=np.abs(true-pred);add("forecast.conformal_radius",dict(actual=true.tolist(),predicted=pred.tolist(),alpha=alpha),dict(radius=np.partition(score,rank-1)[rank-1],rank=rank,calibration_count=n))
    lower=pred-1;upper=pred+1;inside=(true>=lower)&(true<=upper)
    score=(upper-lower)+np.where(true<lower,2/alpha*(lower-true),np.where(true>upper,2/alpha*(true-upper),0))
    add("forecast.interval_score",dict(actual=true.tolist(),lower=lower.tolist(),upper=upper.tolist(),alpha=alpha),dict(score=score.mean(),coverage=inside.mean(),mean_width=np.mean(upper-lower),count=n))
    horizon=3;start=3;actual_windows=np.lib.stride_tricks.sliding_window_view(arr,horizon)[start:];prediction=arr[start-1:len(arr)-horizon]
    err=actual_windows-prediction[:,None]
    add("forecast.rolling_origin_naive",dict(values=v,min_train=start,horizon=horizon),dict(origins=len(err),mae=np.abs(err).mean(axis=0).tolist(),rmse=np.sqrt(np.mean(err**2,axis=0)).tolist()))
    p=2;scale=np.abs(arr[p:]-arr[:-p]).mean();mae=np.abs(true-pred).mean()
    add("forecast.mase",dict(values=v,actual=true.tolist(),predicted=pred.tolist(),period=p),dict(mase=mae/scale,mae=mae,scale=scale))
    # Constant and affine with damping=1 are analytic; other damping values checked by explicit matrix recursion.
    phi=.8;beta=.3;alpha=.6;l=np.array([arr[0],arr[1]-arr[0]])
    M=np.array([[1-alpha,(1-alpha)*phi],[-alpha*beta,phi*(1-alpha*beta)]])
    u=np.array([alpha,alpha*beta])
    for z in arr[1:]:l=M@l+u*z
    forecast=(l[0]+l[1]*phi*(1-phi**np.arange(1,horizon+1))/(1-phi)).tolist()
    add("forecast.damped_holt",dict(values=v,alpha=alpha,beta=beta,phi=phi,horizon=horizon),dict(level=l[0],trend=l[1],forecast=forecast))
    nx,ny=len(first),len(second);pooled=np.sqrt(((nx-1)*np.var(first,ddof=1)+(ny-1)*np.var(second,ddof=1))/(nx+ny-2))
    add("stats.cohen_d",dict(x=first.tolist(),y=second.tolist()),dict(effect=delta/pooled,pooled_sd=pooled,mean_difference=delta))
    probs=rng.random(n);labels=rng.integers(0,2,n);nb=5;ib=np.minimum(nb-1,np.floor(probs*nb).astype(int));rows=[];ece=0.
    for i in range(nb):
        m=ib==i;count=int(m.sum())
        if count:
            pp=probs[m].mean();rr=labels[m].mean();ece+=count/n*abs(pp-rr);rows.append(dict(count=count,mean_predicted=pp,observed_rate=rr))
        else:rows.append(dict(count=0,mean_predicted=None,observed_rate=None))
    add("stats.binary_calibration",dict(actual=labels.tolist(),predicted=probs.tolist(),bins=nb),dict(brier=np.mean((labels-probs)**2),ece=ece,bins=rows))
Path("execution-bridge/p12-reference.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
print("Independent reference cases",len(out))
