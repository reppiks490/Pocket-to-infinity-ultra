import json,random,subprocess
from fractions import Fraction as F
from rank_agreement import evaluate
from sparse_rank_agreement import sparse
def main():
 r=random.Random(2007);cases=[]
 for i in range(240):
    n=1+i%64;cases.append(dict(pairs=[[str(F(r.randrange(-8,9),r.randrange(1,8))),str(F(r.randrange(-8,9),r.randrange(1,8)))] for _ in range(n)],mask=[bool(r.randrange(2)) for _ in range(n)]))
 for i in range(60):
    a=999999999999-i
    cases.append(dict(pairs=[[str(a),'2'],[str(F(a)-F(1,10**12)),'1']],mask=[True,True],large=True))
 cases.append(dict(pairs=[[str(i),str(i//2)] for i in range(64)],mask=[True]*64))
 got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps(cases).encode()));checks=0
 for d,(a,b) in zip(cases,got,strict=True):
    pairs=[p[:] for p in d['pairs']]
    if d.get('large'):pairs[1][0]=f'{int(pairs[0][0])-1}.999999999999'
    full=evaluate({'pairs':pairs});sp=sparse(dict(pairs=[{'x':p[0],'y':p[1]} if m else {'x':p[0]} for p,m in zip(pairs,d['mask'])],places=3,mode='half_even'))
    for x,z in [(full,a),(sp,b)]:
        assert [[v['rank_x'],v['rank_y']] for v in x['rows']]==z['ranks'];assert [x[k] for k in ('cross','sum_x_square','sum_y_square','sign','squared_agreement')]==z['summary'];checks+=len(x['rows'])*2+5
 assert got[-1][0]['summary'][3]==1
 return dict(cases=301,exact_fields=checks,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent exact BigInt doubled rank and centered sums; descriptive matched pairs only, no inference, prediction or installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
