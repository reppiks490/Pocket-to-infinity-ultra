"""Exact formal rational rectangular rank factorization and certificate."""
import re
from fractions import Fraction as F
def evaluate(a):
 if type(a) is not dict or set(a)!={"matrix"}:raise ValueError("matrix schema")
 v=a["matrix"]
 if type(v) is not list or not 1<=len(v)<=8 or type(v[0]) is not list or not 1<=len(v[0])<=8:raise ValueError("bounded matrix")
 m,n=len(v),len(v[0])
 if any(type(row) is not list or len(row)!=n for row in v):raise ValueError("rectangular")
 if any(type(x) is not str or not re.fullmatch(r"[+-]?[0-9]{1,9}(?:/[1-9][0-9]{0,8})?",x) for row in v for x in row):raise ValueError("rational token")
 A=[list(map(F,row)) for row in v]
 R=[row+[F(i==j) for j in range(m)] for i,row in enumerate(A)]
 pivots=[];r=0
 for j in range(n):
  k=next((i for i in range(r,m) if R[i][j]),None)
  if k is None:continue
  R[r],R[k]=R[k],R[r];scale=R[r][j];R[r]=[x/scale for x in R[r]]
  for i in range(m):
   if i!=r:
    c=R[i][j];R[i]=[x-c*y for x,y in zip(R[i],R[r])]
  pivots.append(j);r+=1
  if r==m:break
 C=[[row[j] for j in pivots] for row in A];T=[row[:n] for row in R[:r]];L=[row[n:] for row in R[:r]]
 assert [[sum((C[i][k]*T[k][j] for k in range(r)),F(0)) for j in range(n)] for i in range(m)]==A
 assert [[sum((L[i][k]*C[k][j] for k in range(m)),F(0)) for j in range(r)] for i in range(r)]==[[F(i==j) for j in range(r)] for i in range(r)]
 assert [[T[i][j] for j in pivots] for i in range(r)]==[[F(i==j) for j in range(r)] for i in range(r)]
 if any(x.numerator.bit_length()>4096 or x.denominator.bit_length()>4096 for X in (C,T,L) for row in X for x in row):raise ValueError("aggregate bound")
 def enc(M):return [list(map(str,row)) for row in M]
 return dict(rows=m,columns=n,rank=r,pivot_columns=pivots,column_basis=enc(C),coordinates=enc(T),left_inverse=enc(L),scope="Exact abstract rational matrices only; A=C*T, L*C=I, pivot columns of T form I. Zero rank uses empty basis/coordinate matrices with explicit shape. No physical or predictive interpretation.")
if __name__=="__main__":
 import json,sys
 try:
  raw=sys.stdin.read(65537)
  if len(raw)>65536:raise ValueError("bound")
  def unique(pairs):
   d={}
   for k,v in pairs:
    if k in d:raise ValueError("duplicate")
    d[k]=v
   return d
  print(json.dumps(evaluate(json.loads(raw,object_pairs_hook=unique)),sort_keys=True))
 except (ValueError,TypeError,RecursionError,OverflowError):raise SystemExit(2)
