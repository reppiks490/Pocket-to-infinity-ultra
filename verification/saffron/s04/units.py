"""Saffron S04 exact rational oracle; non-sensitive, offline, no target invocation."""
from fractions import Fraction as F
import json, platform
# canonical SI dimension scale, additive offset; exact constants.
units={
'm':('length',F(1),F(0)),'km':('length',F(1000),F(0)),'cm':('length',F(1,100),F(0)),'in':('length',F(127,5000),F(0)),'ft':('length',F(381,1250),F(0)),
's':('time',F(1),F(0)),'h':('time',F(3600),F(0)),
'm/s':('speed',F(1),F(0)),'km/h':('speed',F(5,18),F(0)),'mph':('speed',F(1397,3125),F(0)),
'K':('temperature',F(1),F(0)),'degC':('temperature',F(1),F('273.15')),'degF':('temperature',F(5,9),F('459.67')*F(5,9)),
'm2':('area',F(1),F(0)),'cm2':('area',F(1,10000),F(0))}
def convert(value,source,target):
    if source not in units or target not in units:raise ValueError('unknown-unit')
    d,f,o=units[source]; e,g,p=units[target]
    if d!=e:raise ValueError('dimension-mismatch')
    x=F(value)
    y=x*f+o
    if d=='temperature' and y<0:raise ValueError('below-absolute-zero')
    return (y-p)/g
cases=[]
vectors=[('1','km','m','1000'),('12','in','ft','1'),('1','in','cm','2.54'),('36','km/h','m/s','10'),('1','mph','m/s','0.44704'),('60','mph','km/h','96.56064'),('1','h','s','3600'),('0','degC','K','273.15'),('32','degF','degC','0'),('212','degF','degC','100'),('-40','degC','degF','-40'),('-273.15','degC','K','0'),('1','m2','cm2','10000'),('1','cm2','m2','0.0001')]
for i,(v,s,t,w) in enumerate(vectors):
    expected=F(w);actual=convert(v,s,t);back=convert(actual,t,s);ok=(actual==expected and back==F(v))
    cases.append(dict(caseId=f'S04-{i}',input=v,source=s,target=t,dimension=units[s][0],sourceScale=str(units[s][1]),sourceOffset=str(units[s][2]),expected=str(expected),actual=str(actual),roundTrip=str(back),tolerance='exact rational',result='PASS' if ok else 'FAIL'))
for v,s,t,w in [('1','m','s','dimension-mismatch'),('1','m2','m','dimension-mismatch'),('-1','K','degC','below-absolute-zero'),('1','C','K','unknown-unit'),('1','m/s','mphh','unknown-unit')]:
    try:actual=str(convert(v,s,t))
    except ValueError as exc:actual=str(exc)
    cases.append(dict(caseId=f'S04-{len(cases)}',input=v,source=s,target=t,expectedRefusal=w,actual=actual,result='REFUSED_AS_EXPECTED' if w==actual else 'FAIL'))
assert convert('100','degC','degF')==F(212)
assert F(100)*F(9,5)!=convert('100','degC','degF') # omit offset, must differ
assert convert(convert('60','mph','km/h'),'km/h','m/s')==convert('60','mph','m/s')
print(json.dumps(dict(scope='standalone exact rational fixture; target not run',base='0514b5150bba9eefd13c2379d87964d62e39334a',python=platform.python_version(),cases=cases,passCount=sum(x['result']=='PASS' for x in cases),refusalCount=sum(x['result']=='REFUSED_AS_EXPECTED' for x in cases),failCount=sum(x['result']=='FAIL' for x in cases),wrongAffineNegativeControlDetected=True),indent=2))
if any(x['result']=='FAIL' for x in cases):raise SystemExit(1)
