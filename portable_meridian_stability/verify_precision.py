"""S01 independently reported high-dynamic-range stability regression."""
import json,math,sys
from fractions import Fraction
from meridian_sensor_ops import OPERATIONS
cases=[]
def ref(a):
    x=list(map(Fraction,a['values']));m=1;levels=[]
    # Exact rational block sums; scaled floating norm is evaluated only at the end.
    while 2*m<=len(x):
        count=len(x)-2*m+1;d=[]
        for i in range(count):
            d.append(float((sum(x[i+m:i+2*m])-sum(x[i:i+m]))/m))
        levels.append(dict(blockSamples=m,tauSeconds=m/a['sampleRate'],pairs=count,deviation=math.hypot(*d)/math.sqrt(2*count)))
        m*=2
    return {'levels':levels}
def add(a):
    expected=ref(a);got=OPERATIONS['sensor.allan'](a)
    for x,y in zip(got['levels'],expected['levels']):
        assert x['blockSamples']==y['blockSamples'] and x['pairs']==y['pairs']
        assert (x['deviation']==0 if y['deviation']==0 else math.isclose(x['deviation'],y['deviation'],rel_tol=1e-12,abs_tol=0)),(x,y)
    cases.append({'route':'sensor.allan','arguments':a,'status':'EXECUTED','result':expected})
base=[0]+[1e6]*511
for exponent in [-10,-16,-20,-22,-23,-24,-25,-26,-28]:
    x=base+base;x[512]=2.**exponent;add({'values':x,'sampleRate':1})
add({'values':base+base,'sampleRate':1})
# Different signs and small residual against a large common scale.
for exponent in [-20,-30,-100,-500]:
    p=2.**exponent;add({'values':[1e6,0.,-1e6,0.,-1e6,p,1e6,0.],'sampleRate':4})
if len(sys.argv)>1:open(sys.argv[1],'w').write(json.dumps(cases))
print(json.dumps({'positive':len(cases),'relative_tolerance':1e-12,'zero_exact':True}))
