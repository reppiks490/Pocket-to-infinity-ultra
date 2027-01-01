"""Independent finite enumeration of mathematical floor/ceil table solutions."""
from fractions import Fraction as F
from itertools import product
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
import random,json,hashlib,math
from pathlib import Path
PINS={'matrix_round.py':'199d634360f77fc6abc2756765d21f032467619d1d364d9da4d0dc7c1a70506e','matrix_coverage.py':'330d5965fd1ab363f97642bc98ee536a30af4bbca05b267fcd43f4e2acc73dcf','matrix_diagnostic.py':'4f8c26dafe755a7e247d974290ae44cce15d6a65bad88e1c90402c4457387d0d'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from matrix_round import round_matrix
from matrix_coverage import audit
from matrix_diagnostic import diagnose
def choices(v):return sorted({math.floor(v),math.ceil(v)})
def margins(rows):return tuple(map(sum,rows)),tuple(map(sum,zip(*rows)))
def main():
 rng=random.Random(20270101);cases=[(2,2,list(x))for x in product([F(0),F(1,2),F(1)],repeat=4)]
 cases += [(2,3,[F(rng.randrange(9),4)for _ in range(6)])for _ in range(120)]
 total=feasible=impossible=variants=0
 for n,m,v in cases:
  rows=[v[i*m:(i+1)*m]for i in range(n)];r,c=margins(rows);solutions=set()
  for z in product(*(choices(x)for x in v)):
   variants+=1;solutions.add(margins([z[i*m:(i+1)*m]for i in range(n)]))
  for rt in product(*(choices(x)for x in r)):
   for ct in product(*(choices(x)for x in c)):
    if sum(rt)!=sum(ct):continue
    d=dict(matrix=[[str(x)for x in row]for row in rows],row_targets=list(map(str,rt)),column_targets=list(map(str,ct)));a=round_matrix(d);total+=1
    if (rt,ct) in solutions:
     feasible+=1;assert a['status']=='feasible';b=[[int(x)for x in row]for row in a['rounded']];assert margins(b)==(rt,ct);assert all(z in choices(x)for x,z in zip(v,[z for row in b for z in row]))
    else:impossible+=1;assert a['status']=='infeasible' and a['rounded'] is None
  for mode,rm in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
   d=dict(matrix=[[str(x)for x in row]for row in rows],mode=mode);a=diagnose(d)
   with localcontext() as ctx:
    ctx.prec=80;b=[[int((D(x.numerator)/D(x.denominator)).quantize(D('1'),rounding=rm))for x in row]for row in rows]
   assert a['rounded']==[list(map(str,row))for row in b]
   br,bc=margins(b);assert a['row_errors']==[str(x-y)for x,y in zip(br,r)] and a['column_errors']==[str(x-y)for x,y in zip(bc,c)]
 for mask in range(64):
  a=audit(dict(columns=3,rows=[{str(j):'0'for j in range(3)if mask>>(i*3+j)&1}for i in range(2)],row_targets=['0','0'],column_targets=['0']*3));assert a['observed']==mask.bit_count();assert (a['full']is not None)==(mask==63)
 assert feasible and impossible
 assert diagnose(dict(matrix=[['1/2','1/2'],['1/2','1/2']],mode='half_even'))['rounded_total']!='2'
 print(json.dumps(dict(matrices=len(cases),enumerated_variants=variants,target_cases=total,feasible=feasible,infeasible=impossible,decimal_diagnostic_cases=2*len(cases),sparse_masks=64,mismatches=0,naive_independent_disconfirmed=True,scope='actual isolated ordinary mathematical tables only'),sort_keys=True,indent=2))
if __name__=='__main__':main()
