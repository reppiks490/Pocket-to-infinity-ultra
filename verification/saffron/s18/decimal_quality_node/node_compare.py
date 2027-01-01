import json,random,subprocess
from fractions import Fraction
from decimal_representation import describe
from decimal_display import rounded
from sparse_decimal import sparse
def main():
 r=random.Random(2237)
 vals=[Fraction(r.randrange(-999999999999,999999999999),r.randrange(1,999999999999)) for _ in range(180)]
 vals += [Fraction(i,2) for i in range(-30,31)]
 vals += [Fraction(999999999998*10**12+i,10**12) for i in range(1,60)]
 vals += [Fraction(1,2**39)]
 got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps([[str(x.numerator),str(x.denominator)] for x in vals]).encode()))
 count=0
 for x,row in zip(vals,got,strict=True):
    a=describe(x)
    for (p,m),z in zip([(p,m) for p in (0,1,2,12,39,40) for m in ('half_even','half_up')],row,strict=True):
       y=rounded(x,p,m)
       assert a['minimum_places']==z['k'] and y['display']==z['display'] and y['tie']==z['tie']
       assert Fraction(y['error'])==Fraction(int(z['errorN']),int(z['errorD']))
       count+=4
 assert got[-1][-1]['display']=='0.0000000000018189894035458564758300781250'
 assert got[-1][-1]['k']==39
 assert rounded(Fraction(-5,2),0,'half_even')['display']!=rounded(Fraction(-5,2),0,'half_up')['display']
 d={'positions':[{}, {'value':None},{'value':False},{'value':'0'},{'value':'1/3'}],'places':2,'mode':'half_even'}
 s=sparse(d);assert s['observed_count']==2 and s['full_exact_count'] is None and s['records'][3]['display']=='0.00'
 return dict(values=len(vals),rounding_cases=12*len(vals),exact_fields=count,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent Node BigInt modular divisibility and nearest scaled-integer distance comparison against Python exact rational values. Sparse sample checked separately. No installed-host or inferred precision claim.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
