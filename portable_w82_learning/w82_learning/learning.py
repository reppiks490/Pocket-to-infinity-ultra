"""Fit small transparent models on caller-supplied rows, in memory, with no downloads."""


import math


from .core import portable, kernel, need, num, integer, arr, obj, choice, U, N, B


VALUE=num(-1e6,1e6)


MATRIX=arr(arr(VALUE,16),140,2)


TEST=arr(arr(VALUE,16),100)


TARGET=arr(VALUE,140,2)


NULLABLE=dict(type=['number','null'],minimum=-1e6,maximum=1e6)


REG=dict(train=[[0],[1],[2],[3]],target=[1,3,5,7],predict=[[1.5],[4]])


@kernel
def zero_vector(n):
    out=[]
    for i in range(n):out.append(0)
    return out


@kernel
def zero_matrix(n,d):
    out=[]
    for i in range(n):out.append(zero_vector(d))
    return out


@kernel
def column_count(train,predict):
    d=len(train[0])
    for r in train:need(len(r)==d,'Training matrix must be rectangular')
    for r in predict:need(len(r)==d,'Prediction features differ from the training data')
    return d


@kernel
def product(a,b):
    total=0
    for i in range(len(a)):total+=a[i]*b[i]
    return total


@kernel
def spd_solve(gram,rhs):
    n=len(rhs)
    L=zero_matrix(n,n)
    forward=zero_vector(n)
    answer=zero_vector(n)
    for i in range(n):
        for j in range(i+1):
            acc=gram[i][j]
            for k in range(j):acc-=L[i][k]*L[j][k]
            if i==j:
                need(acc>1e-18,'Poorly conditioned matrix. Rescale features or increase regularization')
                L[i][i]=math.sqrt(acc)
            else:L[i][j]=acc/L[j][j]
        x=rhs[i]
        for j in range(i):x-=L[i][j]*forward[j]
        forward[i]=x/L[i][i]
    for rev in range(n):
        i=n-1-rev
        x=forward[i]
        for j in range(i+1,n):x-=L[j][i]*answer[j]
        answer[i]=x/L[i][i]
    return answer


@kernel
def quantile_sorted(v,p):
    u=(len(v)-1)*p
    i=math.floor(u)
    return v[i]+(v[math.ceil(u)]-v[i])*(u-i)


@portable('learn.prepare','Fit median imputation and interquartile scaling only on training features, then apply the same transform to held-out rows.',
          dict(train=arr(arr(NULLABLE,16),140,2),predict=arr(arr(NULLABLE,16),100)),
          'train:a predict:a medians:ns scales:ns imputed:i constant_iqr:is',
          dict(train=[[1,2],[3,None],[5,2]],predict=[[None,8],[7,2]]),
          dict(train=[[-1,0],[0,0],[1,0]],predict=[[0,6],[2,0]],constant_iqr=[1],imputed=2))
def prepare(train,predict):
    d=column_count(train,predict)
    medians=[]
    scales=[]
    constant=[]
    for j in range(d):
        values=[]
        for row in train:
            if row[j] is not None:values.append(row[j])
        need(len(values)>0,'Every training column must have an observed value')
        s=sorted(values)
        center=quantile_sorted(s,.5)
        width=quantile_sorted(s,.75)-quantile_sorted(s,.25)
        if width<1e-12:
            width=1
            constant.append(j)
        medians.append(center)
        scales.append(width)
    fitted=[]
    transformed=[]
    missing=0
    for i in range(len(train)+len(predict)):
        row=train[i] if i<len(train) else predict[i-len(train)]
        line=[]
        for j in range(d):
            if row[j] is None:
                line.append(0)
                missing+=1
            else:line.append((row[j]-medians[j])/scales[j])
        if i<len(train):fitted.append(line)
        else:transformed.append(line)
    return dict(train=fitted,predict=transformed,medians=medians,scales=scales,imputed=missing,constant_iqr=constant)


@portable('learn.ridge','Fit a multivariate ridge regression with an unpenalized intercept, predict new rows and report in-sample residuals.',
          dict(train=MATRIX,target=TARGET,predict=TEST,penalty=num(1e-8,1e8)),
          'coefficients:ns intercept:n predictions:ns fitted:ns residuals:ns train_rmse:n',
          dict(**REG,penalty=5),dict(coefficients=[1],intercept=2.5,predictions=[4,6.5],fitted=[2.5,3.5,4.5,5.5]))
def ridge(train,target,predict,penalty):
    d=column_count(train,predict)
    n=len(train)
    need(n==len(target),'Match the number of targets to the number of rows')
    means=zero_vector(d)
    avg=sum(target)/n
    for r in train:
        for j in range(d):means[j]+=r[j]/n
    gram=zero_matrix(d,d)
    rhs=zero_vector(d)
    for i in range(n):
        for j in range(d):
            x=train[i][j]-means[j]
            rhs[j]+=x*(target[i]-avg)
            for k in range(d):gram[j][k]+=x*(train[i][k]-means[k])
    for j in range(d):gram[j][j]+=penalty
    beta=spd_solve(gram,rhs)
    intercept=avg-product(means,beta)
    estimates=[]
    for r in predict:estimates.append(intercept+product(r,beta))
    fitted=[]
    err=[]
    ss=0
    for i in range(n):
        fitted.append(intercept+product(train[i],beta))
        err.append(target[i]-fitted[i])
        ss+=err[i]**2
    return dict(coefficients=beta,intercept=intercept,predictions=estimates,fitted=fitted,residuals=err,train_rmse=math.sqrt(ss/n))


@kernel
def lasso_sweep(features,center,coef,residual,alpha):
    weights=list(coef)
    error=list(residual)
    change=0
    for j in range(len(center)):
        inner=0
        norm=0
        for i in range(len(features)):
            t=features[i][j]-center[j]
            norm+=t*t
            inner+=t*(error[i]+t*weights[j])
        next_value=0
        if norm>1e-16:
            if inner>alpha:next_value=(inner-alpha)/norm
            elif inner < -alpha:next_value=(inner+alpha)/norm
        delta=next_value-weights[j]
        weights[j]=next_value
        change=max(change,abs(delta))
        for i in range(len(features)):error[i]-=(features[i][j]-center[j])*delta
    return dict(beta=weights,residual=error,change=change)


@portable('learn.lasso','Fit sparse linear regression by coordinate descent, minimizing half mean squared error plus an L1 penalty. Reports convergence.',
          dict(train=MATRIX,target=TARGET,predict=TEST,alpha=num(1e-9,1e8),sweeps=integer(1,200)),
          'coefficients:ns intercept:n active:is predictions:ns iterations:i converged:b',
          dict(**REG,alpha=1.25,sweeps=30),dict(coefficients=[1],intercept=2.5,predictions=[4,6.5],converged=True,active=[0]))
def lasso(train,target,predict,alpha,sweeps):
    d=column_count(train,predict)
    n=len(train)
    need(n==len(target),'Supply one target per training row')
    center=zero_vector(d)
    beta=zero_vector(d)
    avg=sum(target)/n
    err=[]
    for i in range(n):
        err.append(target[i]-avg)
        for j in range(d):center[j]+=train[i][j]/n
    for t in range(sweeps):
        update=lasso_sweep(train,center,beta,err,alpha*n)
        err=update['residual']
        beta=update['beta']
        done=update['change']<1e-9
        if done:break
    intercept=avg-product(center,beta)
    active=[]
    for j in range(d):
        if beta[j]!=0:active.append(j)
    forecasts=[]
    for row in predict:forecasts.append(intercept+product(row,beta))
    return dict(coefficients=beta,intercept=intercept,active=active,predictions=forecasts,iterations=t+1,converged=done)
