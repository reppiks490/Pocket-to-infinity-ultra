"""Independent fixed Node BigInt merged-midpoint grid; no generic host."""
import json,subprocess,random
from fractions import Fraction as F
from rebin_bounds import calculate

def main():
    r=random.Random(1837);cases=[]
    for i in range(240):
        a=[0]+sorted(r.sample(range(1,30),r.randrange(0,9)))+[30];b=[0]+sorted(r.sample(range(1,30),r.randrange(0,9)))+[30];m=[r.randrange(20) for _ in a[1:]]
        cases.append(dict(a=list(map(str,a)),b=list(map(str,b)),m=list(map(str,m)),den=str(r.randrange(1,10))))
    for i in range(60):
        base=10**18+i*100
        cases.append(dict(a=list(map(str,[base,base+1,base+3])),b=list(map(str,[base,base+2,base+3])),m=['2','5'],den='7'))
    cases.append(dict(a=list(map(str,range(33))),b=list(map(str,range(33))),m=['1']*32,den='3'))
    got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps(cases).encode()))
    checks=0
    for c,z in zip(cases,got,strict=True):
        a,b=[list(map(F,c[k])) for k in ('a','b')];m=[F(int(x),int(c['den'])) for x in c['m']]
        expected=[[x['lower'],x['upper'],x['possible_sources'],x['forced_sources']] for x in calculate(a,b,m)['target_bins']]
        assert expected==z
        checks+=len(z)*4
    assert got[0][0]!=['wrong','wrong',[],[]]
    return dict(cases=len(cases),exact_field_checks=checks,mismatches=0,high_offset_abstract_cases=60,scope='Internal exact rational arithmetic, including direct-call high-offset controls outside CLI input bounds. Node independent oracle; no installed host or browser parity.',node=subprocess.check_output(['node','--version']).decode().strip())
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
