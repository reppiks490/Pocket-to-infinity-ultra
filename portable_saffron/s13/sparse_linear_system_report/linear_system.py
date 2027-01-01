"""Exact bounded ordinary linear equality system diagnosis."""
import sys,json,re
from fractions import Fraction as F
# 19-digit values permitted for cancellation controls (not unbounded).
DEC=re.compile(r'-?(?:0|[1-9][0-9]{0,18})(?:\.[0-9]{1,18})?\Z')
def need(c,m):
 if not c:raise ValueError(m)
def num(v):need(type(v) is str and DEC.fullmatch(v),'bounded decimal');return F(v)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def solve(d):
 need(type(d) is dict and set(d)=={'matrix','rhs'} and type(d['matrix']) is list and type(d['rhs']) is list,'schema')
 a,b=d['matrix'],d['rhs'];m=len(a);need(1<=m<=12 and len(b)==m and type(a[0]) is list,'row bound');n=len(a[0]);need(1<=n<=12 and all(type(row) is list and len(row)==n for row in a),'column bound')
 A=[[num(x) for x in row] for row in a];B=[num(x) for x in b];r=[row[:]+[B[i]] for i,row in enumerate(A)];T=[[F(int(i==j)) for j in range(m)] for i in range(m)]
 piv=[];k=0
 for j in range(n):
  p=next((i for i in range(k,m) if r[i][j]),None)
  if p is None:continue
  r[k],r[p]=r[p],r[k];T[k],T[p]=T[p],T[k];v=r[k][j];r[k]=[x/v for x in r[k]];T[k]=[x/v for x in T[k]]
  for i in range(m):
   if i==k:continue
   v=r[i][j]
   if v:r[i]=[x-v*y for x,y in zip(r[i],r[k])];T[i]=[x-v*y for x,y in zip(T[i],T[k])]
  piv.append(j);k+=1
  if k==m:break
 free=[j for j in range(n) if j not in piv];bad=next((i for i,row in enumerate(r) if not any(row[:-1]) and row[-1]),None)
 def strs(v):return [str(x) for x in v]
 def residual(v):return [sum(x*y for x,y in zip(row,v))-b for row,b in zip(A,B)]
 float_collision=len(set(tuple(float(x) for x in row) for row in A))<len(set(tuple(row) for row in A))
 report=dict(rows=m,columns=n,rank=len(piv),pivot_columns=piv,free_columns=free,reduced=[strs(row) for row in r],row_transform=[strs(row) for row in T],float_row_collisions=float_collision,particular=None,nullspace=[],residual=None,contradiction=None,scope='Exact ordinary bounded equalities; no statistical conditioning guarantee or physical/financial authority.')
 if bad is not None:
  # Normalize witness to RHS 1: exact linear combination of original equations yields 0=1.
  report.update(status='inconsistent',contradiction=dict(weights=strs([x/r[bad][-1] for x in T[bad]]),rhs='1'));return report
 v=[F(0)]*n
 for i,j in enumerate(piv):v[j]=r[i][-1]
 basis=[]
 for j in free:
  w=[F(0)]*n;w[j]=F(1)
  for i,p in enumerate(piv):w[p]=-r[i][j]
  basis.append(strs(w))
 report.update(status='underdetermined' if free else 'unique',particular=strs(v),nullspace=basis,residual=strs(residual(v)));return report
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(solve(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
