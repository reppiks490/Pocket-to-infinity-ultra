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

@portable('infer.difference_interval','Estimate mean difference X minus Y, Welch confidence limits and a two-one-sided equivalence test against a chosen symmetric margin.',
          dict(x=SAMPLE,y=SAMPLE,confidence=CONF,margin=P),
          'difference:n df:n standard_error:n lower:n upper:n equivalence_p:n equivalent:b estimates:os',
          dict(x=[1,2,3],y=[0,1,2],confidence=.95,margin=4),
          dict(difference=1,df=4,standard_error=(2/3)**.5,equivalent=True))
def diff_interval(x,y,confidence,margin):
    a=sample_moments(x)
    b=sample_moments(y)
    v=a[1]/len(x)
    w=b[1]/len(y)
    need(v+w>0,'At least one sample must vary')
    df=(v+w)**2/(v*v/(len(x)-1)+w*w/(len(y)-1))
    se=math.sqrt(v+w)
    delta=a[0]-b[0]
    half=se*student_quantile((1+confidence)/2,df)
    lo=delta-half
    hi=delta+half
    p=max(student_tails((delta+margin)/se,df)[1],student_tails((delta-margin)/se,df)[0])
    return dict(difference=delta,df=df,standard_error=se,lower=lo,upper=hi,equivalence_p=p,equivalent=p<1-confidence,
                estimates=[dict(label='X minus Y',low=lo,estimate=delta,high=hi)])

@portable('infer.variance_interval','Compute a chi-square confidence interval for variance and standard deviation under independent normal sampling.',
          dict(values=SAMPLE,confidence=CONF),
          'variance:n lower:n upper:n sd:n sd_lower:n sd_upper:n',
          dict(values=[1,2,3],confidence=.95),dict(variance=1,sd=1,lower=1/-math.log(.025),upper=1/-math.log(.975)))
def variance_interval(values,confidence):
    var=sample_moments(values)[1]
    need(var>0,'Zero sample variation')
    df=len(values)-1
    alpha=(1-confidence)/2
    lower=df*var/(2*gamma_quantile(df/2,1-alpha))
    upper=df*var/(2*gamma_quantile(df/2,alpha))
    return dict(variance=var,lower=lower,upper=upper,sd=math.sqrt(var),sd_lower=math.sqrt(lower),sd_upper=math.sqrt(upper))

@portable('infer.variance_ratio','Compare variances of two independent normal samples with a two-sided F test and an interval for variance X over variance Y.',
          dict(x=SAMPLE,y=SAMPLE,confidence=CONF),'ratio:n lower:n upper:n p_value:n',
          dict(x=[2,4,6],y=[1,2,3],confidence=.95),dict(ratio=4,lower=4/39,upper=156,p_value=.4))
def variance_ratio(x,y,confidence):
    a=sample_moments(x)[1]
    b=sample_moments(y)[1]
    need(a>0 and b>0,'Both samples must vary')
    ratio=a/b
    m=len(x)-1
    n=len(y)-1
    alpha=(1-confidence)/2
    l=beta_quantile(m/2,n/2,alpha)
    h=beta_quantile(n/2,m/2,alpha)
    return dict(ratio=ratio,lower=ratio*m*h/(n*(1-h)),upper=ratio*m*(1-l)/(n*l),
                p_value=2*min(f_tails(ratio,m,n)))

@portable('infer.pearson_interval','Compute a Fisher transform confidence interval and two-sided zero-correlation test for paired, approximately bivariate normal data.',
          dict(x=arr(N,512,4),y=arr(N,512,4),confidence=CONF),
          'r:n lower:n upper:n p_value:n n:i',
          dict(x=[1,2,3,4],y=[2,1,4,3],confidence=.95),dict(r=.6,p_value=.4,n=4))
def pearson(x,y,confidence):
    n=len(x)
    need(len(y)==n,'Match pair counts')
    a=sample_moments(x)
    b=sample_moments(y)
    need(a[1]>0 and b[1]>0,'Both variables must vary')
    s=0
    for i in range(n):s+=(x[i]-a[0])*(y[i]-b[0])
    r=s/((n-1)*math.sqrt(a[1]*b[1]))
    need(abs(r)<1-1e-14,'Fisher interval undefined at perfect correlation')
    z=math.atanh(r)
    half=normal_quantile(.5+confidence/2)/math.sqrt(n-3)
    t=r*math.sqrt((n-2)/(1-r*r))
    return dict(r=r,lower=math.tanh(z-half),upper=math.tanh(z+half),p_value=2*min(student_tails(t,n-2)),n=n)

@portable('infer.regression_bands','Estimate mean-response confidence bands and wider individual prediction intervals for a simple homoscedastic Gaussian regression.',
          dict(x=arr(N,512,3),y=arr(N,512,3),at=arr(N,150),confidence=CONF),
          'slope:n intercept:n sigma:n fitted:ns predictions:ns mean_intervals:a prediction_intervals:a extrapolated:is',
          dict(x=[1,2,3,4],y=[3,4,6,7],at=[0,2.5],confidence=.95),
          dict(slope=1.4,intercept=1.5,predictions=[1.5,5],extrapolated=[0]))
def prediction_interval(x,y,at,confidence):
    n=len(x)
    need(len(y)==n,'Provide matched x and y values')
    mx=sum(x)/n
    my=sum(y)/n
    xx=0
    xy=0
    for i in range(n):
        xx+=(x[i]-mx)**2
        xy+=(x[i]-mx)*(y[i]-my)
    need(xx>0,'Predictor must vary')
    slope=xy/xx
    intercept=my-mx*slope
    ss=0
    fitted=[]
    for i in range(n):
        v=my+slope*(x[i]-mx)
        fitted.append(v)
        ss+=(v-y[i])**2
    sigma=math.sqrt(ss/(n-2))
    half=sigma*student_quantile((1+confidence)/2,n-2)
    predicted=[]
    mean_intervals=[]
    intervals=[]
    outside=[]
    lo=min(x)
    hi=max(x)
    for j in range(len(at)):
        point=at[j]
        estimate=my+slope*(point-mx)
        h=1/n+(point-mx)**2/xx
        w=half*math.sqrt(h)
        pred=half*math.sqrt(1+h)
        predicted.append(estimate)
        mean_intervals.append([estimate-w,estimate+w])
        intervals.append([estimate-pred,estimate+pred])
        if point<lo or point>hi:outside.append(j)
    return dict(slope=slope,intercept=intercept,sigma=sigma,fitted=fitted,predictions=predicted,mean_intervals=mean_intervals,
                prediction_intervals=intervals,extrapolated=outside)

@portable('infer.mean_power','Plan balanced two-arm mean comparison sample sizes from a desired standardized effect using normal approximation and expected attrition.',
          dict(difference=P,sd=P,alpha=num(.0001,.3),power=num(.51,.99999),attrition=num(0,.95)),
          'standardized_effect:n analyzed_per_group:i enroll_per_group:i achieved_power:n',
          dict(difference=5,sd=10,alpha=.05,power=.8,attrition=.1),
          dict(standardized_effect=.5,analyzed_per_group=63,enroll_per_group=70))
def mean_power(difference,sd,alpha,power,attrition):
    d=difference/sd
    q=normal_quantile(1-alpha/2)
    n=max(2,math.ceil(2*((q+normal_quantile(power))/d)**2))
    need(n<1e12,'Required sample size exceeds the planning range')
    shift=d*math.sqrt(n/2)
    actual=normal_tails(q-shift)[1]+normal_tails(-q-shift)[0]
    return dict(standardized_effect=d,analyzed_per_group=n,enroll_per_group=math.ceil(n/(1-attrition)),achieved_power=actual)

@portable('infer.experiment_size','Plan a two-sided independent conversion-rate comparison at a specified baseline, alternative and allocation ratio.',
          dict(control_rate=num(.00001,.99999),treatment_rate=num(.00001,.99999),ratio=num(.05,20),alpha=num(.0001,.3),power=num(.51,.9999)),
          'control_n:i treatment_n:i total:i absolute_change:n relative_change:n',
          dict(control_rate=.2,treatment_rate=.3,ratio=1,alpha=.05,power=.8),
          dict(control_n=294,treatment_n=294,total=588,absolute_change=.1,relative_change=.5))
def experiment_size(control_rate,treatment_rate,ratio,alpha,power):
    p=control_rate
    q=treatment_rate
    delta=q-p
    need(abs(delta)>1e-8,'Choose a distinct target conversion rate')
    pooled=(p+q*ratio)/(1+ratio)
    null=math.sqrt(pooled*(1-pooled)*(1+1/ratio))
    alt=math.sqrt(p*(1-p)+q*(1-q)/ratio)
    n=math.ceil(((normal_quantile(1-alpha/2)*null+normal_quantile(power)*alt)/delta)**2)
    need(n<1e12,'Sample requirement outside supported range')
    m=math.ceil(n*ratio)
    return dict(control_n=n,treatment_n=m,total=n+m,absolute_change=delta,relative_change=delta/p)

@portable('infer.study_influence','Assess leave-one-study-out sensitivity of an inverse-variance pooled estimate with a fixed supplied between-study variance.',
          dict(effects=SAMPLE,standard_errors=arr(num(1e-8,1e8),512,2),tau_squared=Z),
          'pooled:n omitted:ns shifts:ns most_influential:i',
          dict(effects=[1,1,4],standard_errors=[.5,.5,.5],tau_squared=0),
          dict(pooled=2,omitted=[2.5,2.5,1],shifts=[.5,.5,-1],most_influential=2))
def influence(effects,standard_errors,tau_squared):
    need(len(effects)==len(standard_errors),'Supply an error for every study')
    weights=[]
    total=0
    for i in range(len(effects)):
        w=1/(standard_errors[i]**2+tau_squared)
        total+=w*effects[i]
        weights.append(w)
    weight=sum(weights)
    mean=total/weight
    omitted=[]
    shifts=[]
    index=0
    for i in range(len(weights)):
        need(weight-weights[i]>weight*1e-12,'One study dominates the precision, rescale or review it')
        estimate=(total-effects[i]*weights[i])/(weight-weights[i])
        omitted.append(estimate)
        shifts.append(estimate-mean)
        if abs(shifts[i])>abs(shifts[index]):index=i
    return dict(pooled=mean,omitted=omitted,shifts=shifts,most_influential=index)

@portable('infer.study_intervals','Generate labeled normal-approximation intervals for independent effect estimates with a pooled row for forest plotting.',
          dict(labels=arr({'type':'string','minLength':1,'maxLength':32},24,2),effects=arr(N,24,2),
               standard_errors=arr(P,24,2),pooled=N,pooled_se=P,confidence=CONF),
          'estimates:os count:i',
          dict(labels=['Site A','Site B'],effects=[1,2],standard_errors=[.5,.5],pooled=1.5,pooled_se=.4,confidence=.95),
          dict(count=3,estimates=[dict(estimate=1),dict(estimate=2),dict(label='Pooled',estimate=1.5)]))
def study_intervals(labels,effects,standard_errors,pooled,pooled_se,confidence):
    need(len(labels)==len(effects)==len(standard_errors),'Provide one label, effect and standard error per study')
    q=normal_quantile((1+confidence)/2)
    rows=[]
    for i in range(len(effects)):
        half=q*standard_errors[i]
        rows.append(dict(label=labels[i],estimate=effects[i],low=effects[i]-half,high=effects[i]+half))
    rows.append(dict(label='Pooled',estimate=pooled,low=pooled-q*pooled_se,high=pooled+q*pooled_se))
    return dict(estimates=rows,count=len(rows))
