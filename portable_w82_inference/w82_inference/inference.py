"""Classical inference, with explicit assumptions, checked tails and uncertainty."""

import math

from .core import portable, kernel, need, integer, num, arr, obj, choice, N, P, Z, U, V

from .learning import zero_vector

from .probability import (normal_quantile, normal_tails, student_quantile, student_tails, gamma_tails, gamma_quantile,
                          beta_quantile, beta_tails, f_tails, log_choose, CONF, DF)

SAMPLE=arr(num(-1e9,1e9),512,2)

SIZES=integer(1,10000000)

EVENTS=integer(0,10000000)

@kernel
def sample_moments(x):
    m=0
    ss=0
    for i in range(len(x)):
        delta=x[i]-m
        m+=delta/(i+1)
        ss+=delta*(x[i]-m)
    return [m,max(0,ss/(len(x)-1))]

@portable('infer.mean_interval','Estimate a normal population mean from an independent sample with a Student t confidence interval and one-sample test.',
          dict(values=SAMPLE,null_mean=N,confidence=CONF),
          'mean:n standard_error:n df:i t:n p_value:n lower:n upper:n',
          dict(values=[8,9,10,11,12],null_mean=10,confidence=.95),
          dict(mean=10,standard_error=.5**.5,df=4,t=0,p_value=1,lower=8.03675683852,upper=11.96324316148))
def mean_interval(values,null_mean,confidence):
    m=sample_moments(values)
    n=len(values)
    se=math.sqrt(m[1]/n)
    need(se>0,'The sample has zero variance')
    t=(m[0]-null_mean)/se
    w=se*student_quantile((1+confidence)/2,n-1)
    return dict(mean=m[0],standard_error=se,df=n-1,t=t,p_value=2*min(student_tails(t,n-1)),lower=m[0]-w,upper=m[0]+w)

@portable('infer.pooled_proportions','Test equality of two independent proportions with a pooled normal score and low-expected-count warning.',
          dict(count_a=EVENTS,size_a=SIZES,count_b=EVENTS,size_b=SIZES),
          'rate_a:n rate_b:n difference:n pooled:n z:n p_value:n small_counts:b',
          dict(count_a=20,size_a=100,count_b=30,size_b=100),
          dict(rate_a=.2,rate_b=.3,difference=-.1,pooled=.25,z=-1.632993161855452,small_counts=False))
def proportions(count_a,size_a,count_b,size_b):
    need(count_a<=size_a and count_b<=size_b,'Positive outcomes exceed the group size')
    pooled=(count_a+count_b)/(size_a+size_b)
    need(0<pooled<1,'Pooled variance is zero')
    a=count_a/size_a
    b=count_b/size_b
    se=math.sqrt(pooled*(1-pooled)*(1/size_a+1/size_b))
    z=(a-b)/se
    return dict(rate_a=a,rate_b=b,difference=a-b,pooled=pooled,z=z,p_value=2*min(normal_tails(z)),
                small_counts=min(size_a,size_b)*min(pooled,1-pooled)<5)

@portable('infer.binomial_exact','Perform an exact two-sided binomial test by summing outcomes no more probable than the observed count under a fixed null.',
          dict(trials=integer(1,5000),successes=integer(0,5000),null_probability=num(1e-9,1-1e-9)),
          'p_value:n null_mass:n included_outcomes:i observed_rate:n',
          dict(trials=10,successes=2,null_probability=.5),
          dict(p_value=112/1024,null_mass=45/1024,included_outcomes=6,observed_rate=.2))
def exact_test(trials,successes,null_probability):
    need(successes<=trials,'Successes exceed trials')
    n=trials
    p=null_probability
    target=log_choose(n,successes)+successes*math.log(p)+(n-successes)*math.log1p(-p)
    total=0
    part=0
    included=0
    for i in range(n+1):
        logp=log_choose(n,i)+i*math.log(p)+(n-i)*math.log1p(-p)
        mass=math.exp(logp)
        total+=mass
        if logp<=target+1e-9:
            part+=mass
            included+=1
    return dict(p_value=min(1,part/total),null_mass=math.exp(target),included_outcomes=included,observed_rate=successes/n)

@portable('infer.poisson_rate','Estimate a constant event rate per exposure with equal-tail exact Garwood confidence limits, including zero observed events.',
          dict(events=integer(0,24000),exposure=P,confidence=CONF),
          'estimate:n lower:n upper:n',
          dict(events=0,exposure=20,confidence=.95),dict(estimate=0,lower=0,upper=-math.log(.025)/20))
def poisson_rate(events,exposure,confidence):
    tail=(1-confidence)/2
    return dict(estimate=events/exposure,lower=gamma_quantile(events,tail)/exposure if events>0 else 0,
                upper=gamma_quantile(events+1,1-tail)/exposure)

@portable('infer.goodness_of_fit','Compare observed category counts with a specified multinomial distribution, allowing degrees of freedom for fitted parameters.',
          dict(counts=arr(EVENTS,100,2),expected_proportions=arr(num(1e-12,1),100,2),fitted_parameters=integer(0,98)),
          'statistic:n df:i p_value:n expected:ns contributions:ns small_expected:i',
          dict(counts=[15,25,20],expected_proportions=[1/3,1/3,1/3],fitted_parameters=0),
          dict(statistic=2.5,df=2,p_value=math.exp(-1.25),contributions=[1.25,1.25,0]))
def goodness(counts,expected_proportions,fitted_parameters):
    need(len(counts)==len(expected_proportions) and abs(sum(expected_proportions)-1)<1e-10,'Align expected probabilities and ensure a sum of one')
    df=len(counts)-1-fitted_parameters
    total=sum(counts)
    need(df>0 and total>0,'Need a positive total and residual degrees of freedom')
    expected=[]
    terms=[]
    small=0
    for i in range(len(counts)):
        e=expected_proportions[i]*total
        terms.append((counts[i]-e)**2/e)
        expected.append(e)
        if e<5:small+=1
    chi=sum(terms)
    return dict(statistic=chi,df=df,p_value=gamma_tails(df/2,chi/2)[1],expected=expected,contributions=terms,small_expected=small)

@portable('infer.independence','Test association in a contingency table with Pearson chi-square, adjusted standardized residuals and a sparse-cell warning.',
          dict(table=arr(arr(EVENTS,40,2),40,2)),
          'statistic:n df:i p_value:n expected:a adjusted_residuals:a sparse:b total:i',
          dict(table=[[10,20],[20,10]]),dict(statistic=20/3,df=1,expected=[[15,15],[15,15]],total=60,sparse=False))
def independence(table):
    d=len(table[0])
    cols=zero_vector(d)
    rows=[]
    for r in table:
        need(len(r)==d,'Use a rectangular table')
        rows.append(sum(r))
        for j in range(d):cols[j]+=r[j]
    need(min(rows)>0 and min(cols)>0,'Remove empty categories')
    total=sum(rows)
    df=(d-1)*(len(table)-1)
    statistic=0
    expected=[]
    residuals=[]
    small=0
    under_one=False
    for i in range(len(table)):
        ex=[]
        adj=[]
        for j in range(d):
            e=rows[i]*cols[j]/total
            ex.append(e)
            delta=table[i][j]-e
            adj.append(delta/math.sqrt(e*(1-rows[i]/total)*(1-cols[j]/total)))
            statistic+=delta**2/e
            if e<5:small+=1
            if e<1:under_one=True
        expected.append(ex)
        residuals.append(adj)
    return dict(statistic=statistic,df=df,p_value=gamma_tails(df/2,statistic/2)[1],expected=expected,
                adjusted_residuals=residuals,sparse=under_one or small>.2*d*len(table),total=total)

@portable('infer.jarque_bera','Check sample skew and excess kurtosis for departure from normality with an asymptotic Jarque–Bera test and small-sample caution.',
          dict(values=arr(N,3000,4)),'skew:n excess_kurtosis:n statistic:n asymptotic_p:n small_sample:b',
          dict(values=[-1,-1,1,1]),dict(skew=0,excess_kurtosis=-2,statistic=2/3,asymptotic_p=math.exp(-1/3),small_sample=True))
def jb(values):
    n=len(values)
    avg=sum(values)/n
    two=0
    three=0
    four=0
    for v in values:
        z=v-avg
        two+=z*z/n
        three+=z**3/n
        four+=z**4/n
    need(two>1e-28,'No detectable variation')
    skew=three/two**1.5
    kurt=four/two**2-3
    stat=n*(skew**2+kurt**2/4)/6
    return dict(skew=skew,excess_kurtosis=kurt,statistic=stat,asymptotic_p=math.exp(-stat/2),small_sample=n<2000)

@portable('infer.durbin_watson','Measure lag-one structure in an ordered residual series using the Durbin–Watson ratio. No distribution-free significance claim.',
          dict(residuals=SAMPLE),'statistic:n numerator:n denominator:n',
          dict(residuals=[1,-1,1,-1]),dict(statistic=3,numerator=12,denominator=4))
def dw(residuals):
    numerator=0
    denom=0
    for i in range(len(residuals)):
        denom+=residuals[i]**2
        if i>0:numerator+=(residuals[i]-residuals[i-1])**2
    need(denom>0,'Residuals are all zero')
    return dict(statistic=numerator/denom,numerator=numerator,denominator=denom)

@portable('infer.order_interval','Construct a distribution-free median interval from order statistics and exact binomial coverage for independent continuous observations.',
          dict(values=SAMPLE,confidence=CONF),'lower:n upper:n coverage:n lower_rank:i upper_rank:i',
          dict(values=[1,2,3,4,5,6,7,8,9,10],confidence=.95),
          dict(lower=2,upper=9,coverage=1-22/1024,lower_rank=2,upper_rank=9))
def order_interval(values,confidence):
    x=sorted(values)
    n=len(x)
    mass=.5**n
    tail=0
    rank=0
    for i in range(n//2):
        if 1-2*(tail+mass)<confidence:break
        rank=i+1
        tail+=mass
        mass*=(n-i)/(i+1)
    need(rank>0,'Sample too small to provide a finite interval at this confidence')
    return dict(lower=x[rank-1],upper=x[n-rank],coverage=1-2*tail,lower_rank=rank,upper_rank=n-rank+1)
