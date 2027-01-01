import json,random,subprocess
from fractions import Fraction
from finite_period import evaluate,parse
from sparse_finite_period import sparse
def main():
 r=random.Random(2207);cases=[];pool=['0','-0','1','2/2','1.0','1/3','-1/3','-2.50','-5/2']
 for i in range(240):
    n=2+i%31;cases.append(dict(values=[r.choice(pool) for _ in range(n)],mask=[bool(r.randrange(2)) for _ in range(n)],periods=r.sample(range(1,n),min(n-1,8))))
 for i in range(60):
    a=999999999999-i;cases.append(dict(values=[str(a),f'{a-1}.999999999999',str(a)],mask=[True,False,True],periods=[1,2]))
 cases.append(dict(values=['0']*128,mask=[i%3!=0 for i in range(128)],periods=list(range(1,65))))
 got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps(cases).encode()));checks=0;candidate_count=0
 for d,(a,b) in zip(cases,got,strict=True):
    f=evaluate({'values':d['values'],'periods':d['periods']});s=sparse({'positions':[{'value':v} if m else {} for v,m in zip(d['values'],d['mask'])],'periods':d['periods']})
    for x,y,z,w in zip(f['candidates'],s['candidates'],a,b,strict=True):
       assert [x[k] for k in ('comparisons','matches','mismatches','mismatch_indices','compatible','whole_repeats','complete_blocks','remainder')]==[z['known'],z['known']-len(z['diffs']),len(z['diffs']),z['diffs'],z['full'],z['whole'],z['blocks'],z['rem']]
       assert [y[k] for k in ('known_direct_pairs','direct_matches','direct_mismatches','direct_mismatch_indices','conflicting_residues','observed_residues','full_compatible','whole_repeats','complete_blocks','remainder','status')]==[w['known'],w['known']-len(w['diffs']),len(w['diffs']),w['diffs'],w['conflict'],w['residues'],w['full'],w['whole'],w['blocks'],w['rem'],w['status']]
       assert y['direct_coverage']==str(Fraction(w['known'],y['declared_direct_pairs']))
       for p in y['witnesses']:
          i,j=p['first'],p['conflict'];assert d['mask'][i] and d['mask'][j] and i%y['period']==j%y['period']==p['residue'] and parse(d['values'][i])!=parse(d['values'][j])
          checks+=5
       checks+=20;candidate_count+=1
 assert got[-1][0][0]['known']==127 and got[-1][0][-1]['whole']
 assert got[-2][0][0]['full'] is False and got[-2][1][0]['full'] is None
 return dict(cases=301,candidates_per_host=candidate_count,exact_fields_and_witness_checks=checks,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent Node BigInt all observed pair-gap divisibility and exact shifted equality, finite abstract inputs only. No inferred values or installed-host claim.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
