"""High precision independent toy cash-flow recurrence oracle."""
import json,random,sys
from decimal import Decimal,getcontext
getcontext().prec=80
D=lambda n:Decimal(str(n))
rng=random.Random(5319)
cases=[]
def put(name,a,v):
 cases.append(dict(route='sheet.'+name.lower(),arguments={'args':a},status='EXECUTED',result={'formula':name,'value':float(v)}))
for i in range(100):
 r=[0,1e-14,.0001,.005,.03,.4,1][i%7];R=D(r);n=2+i%32;due=i%2
 pv=rng.randint(50,5000);pmt=-rng.randint(1,90);fv=rng.randint(-300,300)
 # Independent accumulation of one unit per period, no production formula.
 a=D(0);g=D(1)
 for j in range(n):
  a=(a+due)*(1+R)+(1-due)
  g*=1+R
 q=-(D(pv)*g+D(fv))/a
 put('FV',[r,n,pmt,pv,due],-(D(pv)*g+D(pmt)*a))
 put('PV',[r,n,pmt,fv,due],-(D(fv)+D(pmt)*a)/g)
 put('PMT',[r,n,pv,fv,due],q)
 # Forward toy balance recurrence with separately tracked interest timing.
 b=D(pv);interest=[];principal=[]
 for j in range(n):
  if due:
   iv=D(0) if j==0 else -(b-b/(1+R))
   b=(b+q)*(1+R)
  else:
   iv=-b*R;b=b*(1+R)+q
  interest.append(iv);principal.append(q-iv)
 assert abs(b+D(fv))<D('1e-55')
 k=1+i%n
 put('IPMT',[r,k,n,pv,fv,due],interest[k-1])
 put('PPMT',[r,k,n,pv,fv,due],principal[k-1])
 q0=-D(pv)*g/a;b=D(pv);iv=[];pr=[]
 for j in range(n):
  if due:
   v=D(0) if j==0 else -(b-b/(1+R));b=(b+q0)*(1+R)
  else:
   v=-b*R;b=b*(1+R)+q0
  iv.append(v);pr.append(q0-v)
 start=1+i%n;end=min(start+3,n)
 put('CUMIPMT',[r,n,pv,start,end,due],sum(iv[start-1:end]))
 put('CUMPRINC',[r,n,pv,start,end,due],sum(pr[start-1:end]))
 # Duration: high precision bisection over present-value balance, not inverse formula.
 # Limit rate for numerically resolvable NPER input: extremely high-rate nearly
 # interest-only payments have ill-conditioned duration and are not claimed.
 rr=[0,1e-14,.001,.01,.03][i%5];RR=D(rr);nn=2+i%24
 aa=sum((1+RR)**(-j+due) for j in range(1,nn+1))
 pp=float(-D(pv)/aa);lo=D(0);hi=D(1200)
 for _ in range(160):
  mid=(lo+hi)/2
  ann=mid if RR==0 else (1-(1+RR)**(-mid))/RR*(1+RR*due)
  if D(pv)+D(pp)*ann>0:lo=mid
  else:hi=mid
 put('NPER',[rr,pp,pv,0,due],(lo+hi)/2)
 flows=[-100,0,25,-7,0,80+i];fr=[0,.03,.2][i%3];ri=[0,.02,.1][i%3]
 pos=sum(D(v)*(1+D(ri))**(len(flows)-1-j) for j,v in enumerate(flows) if v>0)
 neg=-sum(D(v)/(1+D(fr))**j for j,v in enumerate(flows) if v<0)
 put('MIRR',[flows,fr,ri],(pos/neg)**(1/D(len(flows)-1))-1)
put('FV',[0,10,-100],D(1000))
put('PMT',[0,10,1000],D(-100))
put('PMT',[0,10,1000,100],D(-110))
put('IPMT',[.1,1,10,100,0,1],D(0))
put('CUMIPMT',[0,10,1000,1,10,1],D(0))
put('CUMPRINC',[0,10,1000,1,10,1],D(-1000))
put('NPER',[0,-2,10],D(5))
for name,args in [('FV',[.1,0,2]),('FV',[1e-20,2,1]),('FV',[.1,2,1,1,2]),('PV',[.1,2,True,3,0]),('PMT',[-.1,2,3]),('IPMT',[.1,4,3,100,0,0]),('PPMT',[.1,1,3,100,0,2]),('CUMIPMT',[.1,3,100,3,2,0]),('CUMPRINC',[.1,3,0,1,3,1]),('NPER',[0,0,10]),('NPER',[.1,5,10]),('MIRR',[[1,2],.1,.2]),('MIRR',[[1,-2,False],.1,.2]),('MIRR',[[0,-1,2],.1,1.1])]:
 cases.append(dict(route='sheet.'+name.lower(),arguments={'args':args},status='REFUSED',result=None))
json.dump(cases,open(sys.argv[1],'w'),allow_nan=False)
