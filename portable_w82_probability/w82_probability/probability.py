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
















@portable('prob.poisson_binomial','Combine unequal independent Bernoulli probabilities into the full count distribution and a minimum-success probability.',
          dict(probabilities=arr(U,320),minimum=integer(0,320)),
          'mass:ns at_least:n expected:n variance:n',
          dict(probabilities=[.2,.5,.8],minimum=2),dict(mass=[.08,.42,.42,.08],at_least=.5,expected=1.5))
def poisson_binomial(probabilities,minimum):
    n=len(probabilities)
    need(minimum<=n,'Minimum exceeds the number of trials')
    weights=zero_vector(n+1)
    weights[0]=1
    variance=0
    for i in range(n):
        p=probabilities[i]
        variance+=p*(1-p)
        for j in range(i+1):
            k=i+1-j
            weights[k]=weights[k]*(1-p)+weights[k-1]*p
        weights[0]*=1-p
    tail=0
    for k in range(minimum,n+1):tail+=weights[k]
    return dict(mass=weights,at_least=min(1,tail),expected=sum(probabilities),variance=variance)


@portable('prob.multinomial','Evaluate an exact categorical count composition and full count covariance matrix under multinomial sampling.',
          dict(counts=arr(integer(0,100000),40,2),probabilities=arr(U,40,2)),
          'mass:n log_mass:n? expected:ns covariance:a',
          dict(counts=[1,1,2],probabilities=[.25,.25,.5]),
          dict(mass=.1875,expected=[1,1,2],covariance=[[.75,-.25,-.5],[-.25,.75,-.5],[-.5,-.5,1]]))
def multinomial(counts,probabilities):
    need(len(counts)==len(probabilities) and abs(sum(probabilities)-1)<=1e-10,'Align counts and probabilities summing to one')
    n=sum(counts)
    log_mass=log_gamma(n+1)
    expected=[]
    covariance=[]
    possible=True
    for i in range(len(counts)):
        p=probabilities[i]
        expected.append(n*p)
        log_mass-=log_gamma(counts[i]+1)
        if counts[i]>0 and p==0:possible=False
        if p>0:log_mass+=counts[i]*math.log(p)
        row=[]
        for j in range(len(counts)):row.append(n*p*((1 if i==j else 0)-probabilities[j]))
        covariance.append(row)
    return dict(mass=min(1,math.exp(log_mass)) if possible else 0,log_mass=log_mass if possible else None,
                expected=expected,covariance=covariance)


@portable('prob.geometric_wait','Estimate the number of attempts to first success at a required reliability and the chance of success within a fixed number.',
          dict(success=num(1e-9,1),trials=integer(1,100000000),reliability=QUANT),
          'within:n attempts_needed:i expected:n still_waiting:n',
          dict(success=.25,trials=2,reliability=.9),dict(within=.4375,attempts_needed=9,expected=4))
def geometric(success,trials,reliability):
    logp=math.log1p(-success) if success<1 else 0
    needed=max(1,math.ceil(math.log1p(-reliability)/logp)) if success<1 else 1
    return dict(within=-math.expm1(trials*logp) if success<1 else 1,attempts_needed=needed,
                expected=1/success,still_waiting=math.exp(trials*logp) if success<1 else 0)


@portable('prob.consecutive_run','Calculate the chance and first-completion distribution of a run of consecutive successes within a fixed horizon.',
          dict(probability=U,run=integer(1,80),trials=integer(1,600)),
          'reached:n still_waiting:n first_completion:ns',
          dict(probability=.5,run=2,trials=3),dict(reached=.375,still_waiting=.625,first_completion=[0,.25,.125]))
def runs(probability,run,trials):
    state=zero_vector(run)
    state[0]=1
    hits=[]
    for i in range(trials):
        hits.append(state[run-1]*probability)
        new=[sum(state)*(1-probability)]
        for j in range(1,run):new.append(state[j-1]*probability)
        state=new
    return dict(reached=min(1,sum(hits)),still_waiting=min(1,sum(state)),first_completion=hits)


@portable('prob.bayes_evidence','Update mutually exclusive hypotheses with conditionally independent observations given a prior and likelihood vectors.',
          dict(prior=arr(U,40,2),likelihoods=arr(arr(U,40,2),100)),
          'posterior:ns history:a log_evidence:n leading_index:i',
          dict(prior=[.75,.25],likelihoods=[[.2,.6],[.4,.8]]),dict(posterior=[1/3,2/3],leading_index=1))
def update(prior,likelihoods):
    need(abs(sum(prior)-1)<=1e-10,'Prior must sum to one')
    post=list(prior)
    history=[]
    logp=0
    for obs in likelihoods:
        need(len(obs)==len(prior),'Include a likelihood for every hypothesis')
        row=[]
        for j in range(len(post)):row.append(post[j]*obs[j])
        z=sum(row)
        need(z>0,'Observation has zero predictive probability')
        logp+=math.log(z)
        for j in range(len(row)):row[j]/=z
        post=row
        history.append(post)
    best=0
    for j in range(len(post)):
        if post[j]>post[best]:best=j
    return dict(posterior=post,history=history,log_evidence=logp,leading_index=best)


@portable('prob.gamma_poisson','Update a gamma shape-rate prior with Poisson event counts and exposure. Report a credible rate interval and next-exposure predictive moments.',
          dict(events=integer(0,10000),exposure=P,prior_shape=SHAPE,prior_rate=P,future_exposure=Z,confidence=CONF),
          'shape:n rate:n posterior_mean:n lower:n upper:n expected_events:n predictive_variance:n',
          dict(events=8,exposure=3,prior_shape=2,prior_rate=2,future_exposure=10,confidence=.95),
          dict(shape=10,rate=5,posterior_mean=2,expected_events=20,predictive_variance=60))
def gamma_poisson(events,exposure,prior_shape,prior_rate,future_exposure,confidence):
    a=events+prior_shape
    b=exposure+prior_rate
    alpha=(1-confidence)/2
    expected=a*future_exposure/b
    return dict(shape=a,rate=b,posterior_mean=a/b,lower=gamma_quantile(a,alpha)/b,
                upper=gamma_quantile(a,1-alpha)/b,expected_events=expected,predictive_variance=expected*(1+future_exposure/b))


@portable('prob.beta_superiority','Compute the exact finite-sum chance that one independent beta-distributed rate exceeds another, for positive integer shapes.',
          dict(a_left=integer(1,3000),b_left=integer(1,3000),a_right=integer(1,3000),b_right=integer(1,3000)),
          'left_higher:n right_higher:n expected_difference:n',
          dict(a_left=2,b_left=1,a_right=1,b_right=1),dict(left_higher=2/3,right_higher=1/3,expected_difference=1/6))
def beta_better(a_left,b_left,a_right,b_right):
    logp=log_gamma(b_left+b_right)+log_gamma(a_right+b_right)-log_gamma(a_right+b_left+b_right)-log_gamma(b_right)
    p=0
    for j in range(a_left):
        p+=math.exp(logp)
        logp+=math.log((a_right+j)*(b_left+j)/((j+1)*(a_right+b_left+b_right+j)))
    p=min(p,1)
    return dict(left_higher=p,right_higher=1-p,expected_difference=a_left/(a_left+b_left)-a_right/(a_right+b_right))


@portable('prob.mutual_information','Measure dependence of two categories from their joint count table using mutual information in bits and directional conditional entropies.',
          dict(counts=arr(arr(Z,50,2),50,2)),'bits:n entropy_x:n entropy_y:n x_given_y:n y_given_x:n normalized:n?',
          dict(counts=[[10,0],[0,10]]),dict(bits=1,entropy_x=1,entropy_y=1,normalized=1,x_given_y=0))
def mutual_info(counts):
    d=len(counts[0])
    cols=zero_vector(d)
    rows=[]
    for r in counts:
        need(len(r)==d,'Use a rectangular joint table')
        rows.append(sum(r))
        for j in range(d):cols[j]+=r[j]
    total=sum(rows)
    need(total>0,'No probability mass')
    hx=0
    hy=0
    bits=0
    for w in rows:
        if w>0:hx-=w/total*math.log2(w/total)
    for w in cols:
        if w>0:hy-=w/total*math.log2(w/total)
    for i in range(len(rows)):
        for j in range(d):
            weight=counts[i][j]
            if weight>0:bits+=weight/total*math.log2(weight*total/(rows[i]*cols[j]))
    bits=max(0,min(hx,hy,bits))
    return dict(bits=bits,entropy_x=hx,entropy_y=hy,x_given_y=hx-bits,y_given_x=hy-bits,
                normalized=bits/math.sqrt(hx*hy) if hx*hy>0 else None)


@portable('prob.weibull_life','Evaluate a Weibull lifetime model, conditional survival over the next operating interval, mean life and median.',
          dict(shape=num(.1,30),scale=P,age=Z,additional=Z),
          'survival:n conditional_survival:n mean_life:n median_life:n',
          dict(shape=1,scale=1000,age=1000,additional=1000),
          dict(survival=1/math.e,conditional_survival=1/math.e,mean_life=1000))
def weibull(shape,scale,age,additional):
    log_age=shape*math.log(age/scale) if age else -800
    initial=math.exp(log_age) if log_age<690 else 1e300
    q=0
    if additional==0:q=1
    elif age>0:
        change=shape*math.log1p(additional/age)
        if change<690 and log_age+change<690:q=math.exp(-initial*math.expm1(change))
    elif shape*math.log(additional/scale)<690:q=math.exp(-(additional/scale)**shape)
    return dict(survival=math.exp(-initial),conditional_survival=q,mean_life=scale*math.exp(log_gamma(1+1/shape)),
                median_life=scale*math.log(2)**(1/shape))


@portable('prob.compound_counts','Aggregate a Poisson number of independent nonnegative integer losses by Panjer recursion, with explicit truncated mass.',
          dict(rate=num(0,100),severity=arr(U,100,2),maximum=integer(1,500)),
          'mass:ns overflow:n mean:n variance:n',
          dict(rate=2,severity=[0,1],maximum=2),
          dict(mass=[math.exp(-2),2*math.exp(-2),2*math.exp(-2)],mean=2,variance=2))
def compound(rate,severity,maximum):
    need(abs(sum(severity)-1)<1e-10,'Severity probabilities must start at zero and sum to one')
    mass=[math.exp(rate*(severity[0]-1))]
    first=0
    second=0
    for j in range(len(severity)):
        first+=j*severity[j]
        second+=j*j*severity[j]
    for i in range(1,maximum+1):
        acc=0
        for j in range(1,min(i+1,len(severity))):acc+=j*severity[j]*mass[i-j]
        mass.append(rate*acc/i)
    return dict(mass=mass,overflow=max(0,1-sum(mass)),mean=rate*first,variance=rate*second)
