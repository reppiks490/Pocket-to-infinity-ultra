"""Special functions and probability models with direct lower and upper tails.

Regularized beta uses a continued fraction, regularized gamma a series below
the transition and a continued fraction above it. Tail probabilities near zero
are evaluated directly. The application validates parameter ranges and finite
iteration limits. The optional reference suite compares with SciPy.
"""

import math

from .core import portable, kernel, need, integer, num, arr, obj, choice, N, Z, P, U, B, V

from .learning import zero_vector, zero_matrix

SHAPE=num(.05,10000)

CONF=num(.001,.999999)

QUANT=num(1e-10,1-1e-10)

DF=num(1,20000)

@kernel
def log_gamma(a):
    need(a>0,'Gamma parameter must be positive')
    value=0
    x=a
    for j in range(12):
        if x>=12:break
        value-=math.log(x)
        x+=1
    q=1/(x*x)
    corr=(1/12+q*(-1/360+q*(1/1260+q*(-1/1680+q*(1/1188-691*q/360360)))))/x
    return value+(x-.5)*math.log(x)-x+.9189385332046727+corr

@kernel
def log_choose(n,k):
    m=min(k,n-k)
    if m<=40:
        v=0
        for j in range(1,m+1):v+=math.log((n+1-j)/j)
        return v
    return log_gamma(n+1)-log_gamma(k+1)-log_gamma(n-k+1)

@kernel
def regular_den(x):
    return x if abs(x)>=1e-150 else 1e-150 if x>=0 else -1e-150

@kernel
def beta_fraction(a,b,x):
    y=a+b
    c=1
    d=1/regular_den(1-y*x/(a+1))
    h=d
    for j in range(1,1025):
        u=a+2*j
        coef=j*(b-j)*x/((u-1)*u)
        d=1/regular_den(1+coef*d)
        c=regular_den(1+coef/c)
        h*=c*d
        coef=-(a+j)*(y+j)*x/(u*(u+1))
        d=1/regular_den(1+coef*d)
        c=regular_den(1+coef/c)
        update=d*c
        h*=update
        if abs(update-1)<3e-14:return h
    need(False,'Incomplete beta did not converge')

@kernel
def beta_tails(a,b,x):
    if x<=0:return [0,1]
    if x>=1:return [1,0]
    leading=math.exp(log_gamma(a+b)-log_gamma(a)-log_gamma(b)+a*math.log(x)+b*math.log1p(-x))
    if x<(a+1)/(a+b+2):
        p=max(0,min(1,leading*beta_fraction(a,b,x)/a))
        return [p,1-p]
    q=max(0,min(1,leading*beta_fraction(b,a,1-x)/b))
    return [1-q,q]

@kernel
def gamma_tails(a,x):
    if x<=0:return [0,1]
    front=math.exp(a*math.log(x)-x-log_gamma(a))
    if x<a+1:
        term=1/a
        total=term
        for k in range(1,4097):
            term*=x/(a+k)
            total+=term
            if term<=total*1e-15:
                p=max(0,min(1,total*front))
                return [p,1-p]
    else:
        b=x+1-a
        c=1e150
        d=1/b
        h=d
        for k in range(1,4097):
            v=k*(a-k)
            b+=2
            c=regular_den(b+v/c)
            d=1/regular_den(b+v*d)
            update=c*d
            h*=update
            if abs(update-1)<1e-14:
                q=max(0,min(1,front*h))
                return [1-q,q]
    need(False,'Incomplete gamma did not converge')

@kernel
def normal_tails(z):
    v=.5*gamma_tails(.5,z*z/2)[1]
    return [1-v,v] if z>=0 else [v,1-v]

@kernel
def normal_quantile(p):
    need(0<p<1,'Choose a probability strictly between zero and one')
    if p==.5:return 0
    low=0
    high=40
    q=min(p,1-p)
    for i in range(70):
        z=(low+high)/2
        if normal_tails(z)[1]>q:low=z
        else:high=z
    return z if p>.5 else -z

@kernel
def student_tails(t,df):
    if abs(t)<1:
        middle=.5*beta_tails(.5,df/2,t*t/(df+t*t))[0]
        return [.5+middle,.5-middle] if t>=0 else [.5-middle,.5+middle]
    tail=.5*beta_tails(df/2,.5,df/(df+t*t))[0]
    return [1-tail,tail] if t>0 else [tail,1-tail]

@kernel
def student_quantile(p,df):
    if p==.5:return 0
    q=min(p,1-p)
    high=1
    low=0
    for j in range(42):
        if student_tails(high,df)[1]<=q:break
        high*=2
    need(high<2**42,'t quantile outside supported range')
    for j in range(65):
        mid=(low+high)*.5
        if student_tails(mid,df)[1]>q:low=mid
        else:high=mid
    return mid if p>.5 else -mid

@kernel
def beta_quantile(a,b,p):
    # Bisection in log-odds accommodates strongly skewed shape parameters.
    low=-700
    high=700
    for k in range(75):
        t=(low+high)/2
        if t<0:
            z=math.exp(t)
            x=z/(1+z)
        else:x=1/(1+math.exp(-t))
        tails=beta_tails(a,b,x)
        smaller=tails[0]<p if p<.5 else tails[1]>1-p
        if smaller:low=t
        else:high=t
    return x

@kernel
def gamma_quantile(a,p):
    low=-700
    high=math.log(a+100*math.sqrt(a)+1000)
    for k in range(75):
        mid=(low+high)/2
        x=math.exp(mid)
        tails=gamma_tails(a,x)
        smaller=tails[0]<p if p<.5 else tails[1]>1-p
        if smaller:low=mid
        else:high=mid
    return x

@kernel
def f_tails(f,numerator,denominator):
    z=f*numerator
    if z<denominator:return beta_tails(numerator/2,denominator/2,z/(denominator+z))
    pair=beta_tails(denominator/2,numerator/2,denominator/(denominator+z))
    return [pair[1],pair[0]]
