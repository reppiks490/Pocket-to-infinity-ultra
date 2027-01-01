import json,random,subprocess
from fractions import Fraction as F
from linear_contrast import evaluate
from sparse_linear_contrast import sparse
def main():
 r=random.Random(2037);cases=[]
 for i in range(240):
    n=1+i%32;cases.append(dict(values=[str(F(r.randrange(-9,10),r.randrange(1,8))) for _ in range(n)],weights=[str(F(r.randrange(-4,5),r.randrange(1,5))) for _ in range(n)],mask=[bool(r.randrange(2)) for _ in range(n)]))
 for i in range(60):
    a=str(999999999999-i);cases.append(dict(values=[a,'1/999999999999',a],weights=['1','1','-1'],mask=[True,True,True]))
 cases.append(dict(values=['0']*32,weights=['0']*32,mask=[False]*32))
 got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps(cases).encode()));checks=0
 for d,(a,b) in zip(cases,got,strict=True):
    ids=['R'+str(i) for i in range(len(d['values']))];c=[dict(id='C',weights=dict(zip(ids,d['weights'])))]
    full=evaluate(dict(rows=[dict(id=k,value=v) for k,v in zip(ids,d['values'])],contrasts=c))['contrasts'][0]
    sp=sparse(dict(rows=[dict(id=k,value=v) if m else dict(id=k) for k,v,m in zip(ids,d['values'],d['mask'])],contrasts=c,places=2,mode='half_even'))['contrasts'][0]
    assert full['contributions']==a['terms']
    assert [full[k] for k in ('total','positive','negative','absolute','weight_sum','offset_invariant','cancellation_fraction')]==a['summary'][1:8]
    assert sp['contributions']==b['terms'] and sp['contribution_states']==b['states']
    assert [sp[k] for k in ('known_total','total','positive','negative','absolute','weight_sum','offset_invariant','cancellation_fraction','complete','determined_contributions','observed_nonzero_weight','zero_weight_count')]==b['summary']
    checks+=3*len(ids)+19
 assert got[-1][1]['summary'][1]=='0' and got[-1][1]['summary'][10]==0
 return dict(cases=301,exact_fields=checks,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent exact BigInt abstract signed contrast arithmetic, no inference or prediction or installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
