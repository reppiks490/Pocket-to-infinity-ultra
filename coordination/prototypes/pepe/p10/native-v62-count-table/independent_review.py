"""Independent exact count-table algebra oracle; no statistical inference."""
import random,json
from fractions import Fraction as F
from contingency import evaluate
rng=random.Random(62);checks=0;cases=0
tables=[[[0,0],[0,0]],[[0,0],[3,5]],[[1,1],[1,0]],[[999999999999]*16 for _ in range(16)]]
for _ in range(180):
 n=rng.randrange(2,17);k=rng.randrange(2,17)
 a=[[rng.randrange(1000000000000) if rng.randrange(5) else 0 for j in range(k)] for i in range(n)]
 if rng.randrange(3)==0:a[0]=[0]*k
 if rng.randrange(3)==0:
  for row in a:row[-1]=0
 tables.append(a)
for a in tables:
 n,k=len(a),len(a[0]);z=evaluate({"counts":a});total=sum(sum(row) for row in a)
 rs=[sum(a[i][j] for j in range(k)) for i in range(n)];cs=[sum(a[i][j] for i in range(n)) for j in range(k)]
 assert z["rows"]==n and z["columns"]==k and z["total"]==total and z["row_totals"]==rs and z["column_totals"]==cs;checks+=5
 metric=F(0);zeros=0
 if total:
  metric=sum((F(total*a[i][j]**2,rs[i]*cs[j]) for i in range(n) for j in range(k) if rs[i]*cs[j]),F(0))-total
  zeros=sum(not (rs[i]*cs[j]) for i in range(n) for j in range(k))
 assert z["descriptive_chi_square"]==(str(metric) if total else None) and z["zero_expected_cells"]==(zeros if total else None);checks+=2
 for i in range(n):
  for j in range(k):
   v=a[i][j];p=rs[i]*cs[j];q=total*v-p
   rec={"row":i,"column":j,"count":v,"expected":str(F(p,total)) if total else None,"residual":str(F(q,total)) if total else None,"contribution":str(F(q*q,total*p)) if total and p else None}
   assert rec==z["cells"][i*k+j],(rec,z["cells"][i*k+j]);checks+=len(rec)
 assert len(z["cells"])==n*k;checks+=1;cases+=1
print(json.dumps({"cases":cases,"field_checks":checks,"scope":"Abstract integer table descriptive reference only, not inference."}))
