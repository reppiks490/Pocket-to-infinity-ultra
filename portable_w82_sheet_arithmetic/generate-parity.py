"""Independent high-precision reference for fictional spreadsheet arithmetic."""
import json,random,sys
from decimal import Decimal,getcontext
getcontext().prec=60
D=lambda n:Decimal(str(n))
rng=random.Random(5209)
cases=[]
def put(name,a,v):
 cases.append(dict(route='sheet.'+name.lower(),arguments={'args':a},status='EXECUTED',result={'formula':name,'value':float(v)}))
for i in range(100):
 cost=rng.randint(1,100000);salvage=rng.randint(0,cost);life=1+i%40;period=1+i%life;factor=[.5,1,1.5,2,3][i%5]
 put('SLN',[cost,salvage,life],D(cost-salvage)/D(life))
 put('SYD',[cost,salvage,life,period],D(cost-salvage)*D(life-period+1)/sum(D(j) for j in range(1,life+1)))
 # Closed-form declining book before and after, capped at salvage.
 decay=max(D(0),D(1)-D(factor)/D(life))
 before=max(D(salvage),D(cost)*decay**(period-1));after=max(D(salvage),D(cost)*decay**period)
 put('DDB',[cost,salvage,life,period,factor],before-after)
 r=[1e-14,.001,.01,.1,.5,1.][i%6];n=1+i%365
 put('EFFECT',[r,n],(D(1)+D(r)/n)**n-D(1))
 put('NOMINAL',[r,n],D(n)*((D(1)+D(r))**(D(1)/n)-D(1)))
 pv=rng.randint(1,1000);fv=rng.randint(1,2000);n=1+i%1200
 put('RRI',[n,pv,fv],(D(fv)/D(pv))**(D(1)/n)-D(1))
 rates=[rng.randint(0,100)/100 for j in range(1+i%12)];principal=rng.randint(-100,100)
 v=D(principal)
 for rr in rates:v*=D(1)+D(rr)
 put('FVSCHEDULE',[principal,rates],v)
 pv=rng.randint(1,1000);fv=pv+rng.randint(0,1000);r=[.0001,.001,.01,.1,1][i%5]
 put('PDURATION',[r,pv,fv],(D(fv)/D(pv)).ln()/(D(1)+D(r)).ln())
 flows=[rng.randint(-100,100) for j in range(4 if i%2==0 else 1+i%32)]
 args=[r,*flows] if i%2==0 else [r,flows]
 put('NPV',args,sum(D(v)/(D(1)+D(r))**(j+1) for j,v in enumerate(flows)))
put("DDB",[100,20,1,1,2],D(80))
put("DDB",[100,20,2,2,2],D(0))
put("RRI",[1,1000000000000,999999999999],D(-1)/D(1000000000000))
put("PDURATION",[1e-14,999999999999,1000000000000],(D(1000000000000)/D(999999999999)).ln()/(D(1)+D("1e-14")).ln())
put("NPV",[0,[4,-3,7]],D(8))
for name,args in [('SLN',[4,5,2]),('SLN',[5,1,0]),('SYD',[5,1,3,4]),('DDB',[10,0,4,2,4]),('EFFECT',[0,12]),('NOMINAL',[.1,366]),('RRI',[0,1,2]),('FVSCHEDULE',[10,[.1,True]]),('PDURATION',[.1,2,1]),('NPV',[.1,[1,None]]),('NPV',[.1,[]]),('DDB',[10,5,4,2.5])]:
 cases.append(dict(route='sheet.'+name.lower(),arguments={'args':args},status='REFUSED',result=None))
json.dump(cases,open(sys.argv[1],'w'),allow_nan=False)
