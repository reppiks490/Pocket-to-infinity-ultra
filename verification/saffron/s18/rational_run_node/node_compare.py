import json,random,subprocess
from run_length import evaluate,decode
from sparse_run_length import sparse
def main():
 r=random.Random(2107);cases=[];pool=['0','-0','1','2/2','1.0','1/3','-1/3','-2.50','-5/2']
 for i in range(240):
    n=1+i%256;cases.append(dict(values=[r.choice(pool) for _ in range(n)],mask=[bool(r.randrange(2)) for _ in range(n)]))
 for i in range(60):
    a=999999999999-i;cases.append(dict(values=[str(a),f'{a-1}.999999999999',str(a)],mask=[True,False,True]))
 cases.append(dict(values=['0','1']*128,mask=[True]*256))
 got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps(cases).encode()));checks=0
 for d,(a,b) in zip(cases,got,strict=True):
    f=evaluate({'values':d['values']});s=sparse({'positions':[{'value':v} if m else {} for v,m in zip(d['values'],d['mask'])]})
    assert f['runs']==a['runs'] and f['transition_count']==a['full'] and decode({'runs':a['runs']})==f['values']
    assert s['observed_runs']==b['runs'] and (s['known_adjacent_edges'],s['known_transitions'],s['full_transition_count'])==(b['known'],b['trans'],b['full'])
    checks+=4*(len(a['runs'])+len(b['runs']))+len(d['values'])+4
 assert got[-1][0]['full']==255
 return dict(cases=301,exact_fields=checks,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent BigInt canonical rational comparison and neighbor boundary runs; actual isolated Python/Node, no installed host or temporal inference.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
