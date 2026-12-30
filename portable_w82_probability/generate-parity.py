"""Synthetic probability calculations only; independent mathematical/SciPy oracles."""
import itertools,json,math,random,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from w82_probability_entry import checked
from scipy import stats,integrate
r=random.Random(20261230);cases=[];oracle_count=0
def near(a,b):
    if isinstance(a,(float,int)) and not isinstance(a,bool) and isinstance(b,(float,int)) and not isinstance(b,bool):
        assert math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-12),(a,b)
    elif isinstance(a,list) and isinstance(b,list):
        assert len(a)==len(b)
        for x,y in zip(a,b):near(x,y)
    else:assert a==b,(a,b)
def add(name,args,expected):
    global oracle_count
    out=checked('prob.'+name,args)
    for k,v in expected.items():near(out[k],v)
    oracle_count+=len(expected);cases.append(dict(route='prob.'+name,arguments=args,status='EXECUTED',result=out))
def bern_mass(ps):
    mass=[0.0]*(len(ps)+1)
    for bits in itertools.product((0,1),repeat=len(ps)):
        mass[sum(bits)]+=math.prod(p if b else 1-p for p,b in zip(ps,bits))
    return mass
for i in range(100):
    ps=[r.choice([0,.1,.25,.5,.8,1]) for _ in range(r.randrange(1,8))];k=r.randrange(len(ps)+1);m=bern_mass(ps)
    add('poisson_binomial',dict(probabilities=ps,minimum=k),dict(mass=m,at_least=sum(m[k:]),expected=sum(ps),variance=sum(p*(1-p) for p in ps)))
    cnt=[r.randrange(0,7) for _ in range(3)];p=[.25,.25,.5];n=sum(cnt)
    lm=math.factorial(n)/math.prod(math.factorial(x) for x in cnt)*math.prod(v**x for v,x in zip(p,cnt))
    cov=[[n*p[j]*((j==k)-p[k]) for k in range(3)] for j in range(3)]
    add('multinomial',dict(counts=cnt,probabilities=p),dict(mass=lm,log_mass=math.log(lm),expected=[n*x for x in p],covariance=cov))
    p=r.choice([.1,.25,.5,.8,1]);n=r.randrange(1,30);goal=r.choice([.5,.8,.9,.99])
    need=1
    while 1-(1-p)**need<goal-1e-15:need+=1
    # Avoid half-even boundary rounding when exact target can be represented by finite trial counts.
    log_needed=1 if p==1 else max(1,math.ceil(math.log1p(-goal)/math.log1p(-p)))
    assert need==log_needed or abs((1-(1-p)**need)-goal)<1e-14
    add('geometric_wait',dict(success=p,trials=n,reliability=goal),dict(within=1-(1-p)**n,expected=1/p,still_waiting=(1-p)**n))
    p=r.choice([0,.15,.5,.8,1]);n=r.randrange(2,9);k=r.randrange(1,5);hits=[0.0]*n;miss=0
    for bs in itertools.product((0,1),repeat=n):
        w=math.prod(p if b else 1-p for b in bs);run=0;first=None
        for j,b in enumerate(bs):
            run=run+1 if b else 0
            if run==k:first=j;break
        if first is None:miss+=w
        else:hits[first]+=w
    add('consecutive_run',dict(probability=p,run=k,trials=n),dict(reached=sum(hits),still_waiting=miss,first_completion=hits))
    prior=[.2,.3,.5];observations=[[r.uniform(.1,.9) for _ in prior] for _ in range(3)]
    history=[]
    for t in range(1,4):
        joint=[prior[j]*math.prod(obs[j] for obs in observations[:t]) for j in range(3)]
        history.append([x/sum(joint) for x in joint])
    add('bayes_evidence',dict(prior=prior,likelihoods=observations),dict(posterior=history[-1],history=history,log_evidence=math.log(sum(joint)),leading_index=max(range(3),key=lambda j:history[-1][j])))
    ev=r.randrange(0,20);exp=r.uniform(.2,10);shape=r.uniform(.3,5);rate=r.uniform(.3,5);future=r.uniform(0,10);confidence=.9
    a=ev+shape;b=exp+rate;lo,hi=stats.gamma.ppf([(1-confidence)/2,(1+confidence)/2],a,scale=1/b);mean=a*future/b
    add('gamma_poisson',dict(events=ev,exposure=exp,prior_shape=shape,prior_rate=rate,future_exposure=future,confidence=confidence),dict(shape=a,rate=b,posterior_mean=a/b,lower=float(lo),upper=float(hi),expected_events=mean,predictive_variance=mean*(1+future/b)))
    al,bl,ar,br=[r.randrange(1,13) for _ in range(4)]
    q,_=integrate.quad(lambda x:stats.beta.pdf(x,al,bl)*stats.beta.cdf(x,ar,br),0,1,epsabs=1e-12,epsrel=1e-12)
    add('beta_superiority',dict(a_left=al,b_left=bl,a_right=ar,b_right=br),dict(left_higher=q,right_higher=1-q,expected_difference=al/(al+bl)-ar/(ar+br)))
    counts=[[r.randrange(0,12) for _ in range(3)] for _ in range(2)];counts[0][0]+=1
    rs=[sum(row) for row in counts];cs=[sum(row[j] for row in counts) for j in range(3)]
    hx=float(stats.entropy(rs,base=2));hy=float(stats.entropy(cs,base=2));hxy=float(stats.entropy([x for row in counts for x in row],base=2));mi=max(0,min(hx,hy,hx+hy-hxy))
    add('mutual_information',dict(counts=counts),dict(bits=mi,entropy_x=hx,entropy_y=hy,x_given_y=hx-mi,y_given_x=hy-mi,normalized=mi/math.sqrt(hx*hy) if hx*hy else None))
    sh=r.uniform(.5,3);scale=r.uniform(1,10);age=r.uniform(0,5);extra=r.uniform(0,4);model=stats.weibull_min(sh,scale=scale)
    add('weibull_life',dict(shape=sh,scale=scale,age=age,additional=extra),dict(survival=float(model.sf(age)),conditional_survival=float(model.sf(age+extra)/model.sf(age)),mean_life=float(model.mean()),median_life=float(model.median())))
    rate=r.uniform(0,5);sev=[.25,.5,.25];limit=8
    mass=[0.0]*(limit+1);coeff=[1.0]+[0.0]*limit
    for j in range(80):
        w=math.exp(-rate)*rate**j/math.factorial(j)
        mass=[a+w*b for a,b in zip(mass,coeff)]
        coeff=[sum(coeff[k-t]*sev[t] for t in range(min(k+1,len(sev)))) for k in range(limit+1)]
    assert stats.poisson.sf(79,rate)<1e-14
    add('compound_counts',dict(rate=rate,severity=sev,maximum=limit),dict(mass=mass,overflow=max(0,1-sum(mass)),mean=rate,variance=1.5*rate))
Path(sys.argv[1]).write_text(json.dumps(cases,allow_nan=False));print('independent reference cases',len(cases),'checked result fields',oracle_count)
