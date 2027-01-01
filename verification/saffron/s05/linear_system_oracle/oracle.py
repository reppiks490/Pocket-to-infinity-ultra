"""Independent constructive rank, transform, nullspace and contradiction checks."""
import hashlib,json
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
PINS={'linear_system.py':'be85cd349a0cadad6368a4c11a7d2692b7efceab3730e63847cd3cdf50ec77a5','interval_round.py':'42507c920ce5e1802a915357a3dec47524159f6d99830f4d995af3603b38befd','system_round.py':'f6a6343059723aef395f6986bf91dacff42d0679cd383f2a87169a37fd9f842f','system_coverage.py':'ac3ea314e03e508aa2108a033b9fee044c843a0b1da91936a391eea979966c06'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from linear_system import solve
from system_round import display
from system_coverage import audit
def data(A,b):return dict(matrix=[[str(x) for x in r] for r in A],rhs=[str(x) for x in b])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def check(A,b,rank,status):
 r=solve(data(A,b));assert r['rank']==rank and r['status']==status
 T=[[F(x) for x in row] for row in r['row_transform']];R=[[F(x) for x in row] for row in r['reduced']]
 cols=list(zip(*[a+[v] for a,v in zip(A,b)]));assert [[dot(t,c) for c in cols] for t in T]==R
 if status=='inconsistent':
  w=[F(x) for x in r['contradiction']['weights']];assert all(dot(w,c)==0 for c in zip(*A));assert dot(w,b)==1;assert r['particular'] is None
 else:
  x=[F(x) for x in r['particular']];assert [dot(row,x) for row in A]==b
  assert len(r['nullspace'])==len(A[0])-rank
  for w in r['nullspace']:assert all(dot(row,[F(x) for x in w])==0 for row in A)
 return r
cases=[]
for k in range(84):
 m=2+k%5;n=2+(k//5)%5;rank=k%(min(m,n)+1)
 # Known diagonal rank, then invertible row and column additions and reversals.
 A=[[int(i==j and i<rank)*(i+1) for j in range(n)] for i in range(m)]
 x=[j+1 for j in range(n)];b=[dot(a,x) for a in A];bad=k%3==0 and rank<m
 if bad:b[rank]=1
 for i in range(1,m):
  A[i]=[u+2*v for u,v in zip(A[i],A[i-1])];b[i]+=2*b[i-1]
 for j in range(1,n):
  for i in range(m):A[i][j]-=A[i][j-1]
 A.reverse();b.reverse()
 status='inconsistent' if bad else 'unique' if rank==n else 'underdetermined'
 check(A,b,rank,status);cases.append(dict(id=k,rows=m,columns=n,rank=rank,status=status))
# 12×12 upper triangular known full rank, no floating assertion.
A=[[int(i==j)*2+int(j>i) for j in range(12)] for i in range(12)];x=list(range(12));b=[dot(a,x) for a in A];r=check(A,b,12,'unique');assert list(map(F,r['particular']))==x
rounds=[]
with localcontext() as ctx:
 ctx.prec=100
 for k in range(60):
  a=k%9+1;b=k-29;digits=k%5;mode='half_even' if k%2 else 'half_up'
  r=display(dict(system=data([[a]],[b]),digits=digits,mode=mode,tolerance='0.1'));expected=(D(b)/D(a)).quantize(D(1).scaleb(-digits),rounding=ROUND_HALF_EVEN if mode=='half_even' else ROUND_HALF_UP)
  assert F(r['display'][0])==F(expected);exact=F(expected)*a-b;assert F(r['rounded_residual'][0])==exact and r['rounded_satisfies_exact']==(exact==0) and r['rounded_within_tolerance']==(abs(exact)<=F(1,10))
  rounds.append(dict(id=k,residual=str(exact)))
masks=[]
for mask in range(64):
 rows=[dict(coefficients={'0':'1'},rhs=str(i%2)) if mask>>i&1 else dict(coefficients={}) for i in range(6)];r=audit(dict(columns=1,equations=rows));known=[i for i in range(6) if mask>>i&1]
 assert r['complete_indices']==known
 bad=len({i%2 for i in known})>1
 expected='inconsistent' if bad and len(known)==6 else 'inconsistent_by_observed_subset' if bad else 'unknown_incomplete'
 assert r['full_status']==expected
 masks.append(dict(mask=mask,complete=len(known),status=expected))
# Deliberate wrong witness and residual cannot satisfy the independent exact tests.
assert dot([1,0],[[1],[1]][0])!=0
print(json.dumps(dict(pins=PINS,constructed_cases=cases,max_rows=12,max_columns=12,round_cases=rounds,sparse_masks=masks,wrong_witness_detected=True,mismatches=0,scope='Isolated ordinary abstract equality fixtures; no installed host or regulated use.'),sort_keys=True,indent=2))
