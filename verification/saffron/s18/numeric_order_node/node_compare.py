import json,random,subprocess
from order_audit import evaluate
from sparse_order_audit import sparse
def main():
 r=random.Random(2137);cases=[];pool=['0','-0','1','2/2','1.0','1/3','-1/3','-2.50','-5/2']
 for i in range(240):
    n=1+i%128;cases.append(dict(values=[r.choice(pool) for _ in range(n)],mask=[bool(r.randrange(2)) for _ in range(n)]))
 for i in range(60):
    a=999999999999-i;cases.append(dict(values=[str(a),f'{a-1}.999999999999',str(a)],mask=[True,True,False]))
 cases.append(dict(values=list(map(str,range(128,0,-1))),mask=[True]*128))
 got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps(cases).encode()));checks=0
 for d,(a,b) in zip(cases,got,strict=True):
    f=evaluate({'values':d['values']});s=sparse({'positions':[{'value':v} if m else {} for v,m in zip(d['values'],d['mask'])]})
    assert [f[k] for k in ('less','equal','greater','pairs')]==a['summary']
    assert [s['observed_'+k] for k in ('less','equal','greater','pairs')]==b['summary']
    assert f['stable_sorted_indices']==a['sorted'] and s['observed_sorted_indices']==b['sorted']
    for x,z in [(f,a),(s,b)]:
        assert [[v[k] for k in ('earlier_less','earlier_equal','earlier_greater')] for v in x['records']]==z['rows']
        checks+=3*len(x['records'])+len(z['sorted'])+4
 assert got[-1][0]['summary'][2]==8128
 return dict(cases=301,exact_fields=checks,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent Node BigInt pair comparisons and stable original numeric index order. No ranking people, inference, prediction, finance or installed host.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
