"""Independent numerical references on artificial, non-personal toy data."""
import json,math,random,sys
import numpy as np
rng=random.Random(491)
cases=[]
def add(route,args,result):
    cases.append(dict(route=route,arguments=args,status='EXECUTED',result=result))
for i in range(300):
    n=3+i%10; d=1+i%5
    train=[[float(rng.randint(-20,20)) if r==0 or (r+c+i)%5 else None for c in range(d)] for r in range(n)]
    if i%5==0:
        for row in train:row[-1]=2.
    pred=[[None if (r+c+i)%4==0 else float(rng.randint(-50,50)) for c in range(d)] for r in range(1+i%4)]
    med=[];scale=[];constant=[]
    for j in range(d):
        a=[r[j] for r in train if r[j] is not None]
        q=np.quantile(a,[.25,.5,.75]);med.append(float(q[1]))
        width=float(q[2]-q[0])
        if width<1e-12:constant.append(j);width=1.
        scale.append(width)
    def transform(rows):return [[0 if v is None else (v-med[j])/scale[j] for j,v in enumerate(row)] for row in rows]
    args=dict(train=train,predict=pred)
    add('learn.prepare',args,dict(train=transform(train),predict=transform(pred),medians=med,scales=scale,imputed=sum(v is None for r in train+pred for v in r),constant_iqr=constant))
    x=np.array([[rng.randint(-5,5) for c in range(d)] for r in range(n)],float)
    y=np.array([rng.randint(-12,12) for r in range(n)],float)
    p=np.array([[rng.randint(-5,5) for c in range(d)] for r in range(1+i%4)],float)
    penalty=(i%11+1)/2.
    centered=x-x.mean(axis=0);beta=np.linalg.solve(centered.T@centered+penalty*np.eye(d),centered.T@(y-y.mean()))
    intercept=float(y.mean()-x.mean(axis=0)@beta);f=x@beta+intercept;err=y-f
    add('learn.ridge',dict(train=x.tolist(),target=y.tolist(),predict=p.tolist(),penalty=penalty),dict(coefficients=beta.tolist(),intercept=intercept,predictions=(p@beta+intercept).tolist(),fitted=f.tolist(),residuals=err.tolist(),train_rmse=float(np.sqrt(np.mean(err**2)))))
    # Orthogonal Walsh columns give a closed-form independent L1 solution.
    d=1+i%3
    orth=np.array([[-1,-1,1],[-1,1,-1],[1,-1,-1],[1,1,1]],float)[:,:d]
    slopes=np.array([rng.randint(-8,8) for _ in range(d)],float)
    offset=float(rng.randint(-8,8));alpha=(i%4+1)*.5
    y=orth@slopes+offset;beta=np.sign(slopes)*np.maximum(np.abs(slopes)-alpha,0)
    pred=np.array([[rng.randint(-3,3) for _ in range(d)] for _ in range(1+i%3)],float)
    sweeps=1 if i%7==0 else 12
    # First exact soft threshold, second zero delta; all-zero first iteration converges immediately.
    initial_zero=not bool(np.any(beta))
    count=1 if initial_zero or sweeps==1 else 2
    add('learn.lasso',dict(train=orth.tolist(),target=y.tolist(),predict=pred.tolist(),alpha=alpha,sweeps=sweeps),dict(coefficients=beta.tolist(),intercept=offset,active=np.flatnonzero(beta).tolist(),predictions=(pred@beta+offset).tolist(),iterations=count,converged=initial_zero or sweeps>1))
for route,args in [('learn.prepare',dict(train=[[None,1],[None,2]],predict=[[2,3]])),('learn.prepare',dict(train=[[1],[2,3]],predict=[[3]])),('learn.ridge',dict(train=[[1],[2]],target=[3,4,5],predict=[[3]],penalty=1)),('learn.ridge',dict(train=[[1],[2]],target=[3,4],predict=[[3,4]],penalty=1)),('learn.lasso',dict(train=[[1],[2]],target=[3,4,5],predict=[[3]],alpha=1,sweeps=10)),('learn.lasso',dict(train=[[1],[2]],target=[3,4],predict=[[3,4]],alpha=1,sweeps=10))]:
    cases.append(dict(route=route,arguments=args,status='REFUSED',result=None))
json.dump(cases,open(sys.argv[1],'w'),allow_nan=False)
