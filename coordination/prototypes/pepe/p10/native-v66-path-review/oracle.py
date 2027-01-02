"""Independent exact abstract path signature reference; no physical interpretation."""
import random,json
from fractions import Fraction as F
from path_signature import evaluate
rng=random.Random(6605)
def convert(P):return {"points":[[str(v) for v in p] for p in P]}
def parse(z):return [F(v) for v in z["level1"]],[[F(v) for v in row] for row in z["level2"]]
cases=[[[F(0),F(0)],[F(0),F(0)]],[[F(0),F(0)],[F(3),F(0)],[F(3),F(2)],[F(0),F(2)],[F(0),F(0)]]]
for i in range(192):
 n=rng.randrange(3,65)
 cases.append([[F(rng.randrange(-500,501),rng.randrange(1,11)) for k in range(2)] for _ in range(n)])
checks=0;composition=0
for P in cases:
 z=evaluate(convert(P));L,S=parse(z);x0,y0=P[0];dx=P[-1][0]-x0;dy=P[-1][1]-y0
 # Direct exact trapezoid integral on each coordinate against increment in the other.
 expected=[[sum(((a[i]+b[i])/2-P[0][i])*(b[j]-a[j]) for a,b in zip(P,P[1:])) for j in range(2)] for i in range(2)]
 assert L==[dx,dy] and S==expected and F(z["signed_area"])==(expected[0][1]-expected[1][0])/2;checks+=7
 # Reversal: level2 reverse equals level2 transpose; level1 negates.
 Lv,Sv=parse(evaluate(convert(P[::-1])));assert Lv==[-dx,-dy] and Sv==[list(k) for k in zip(*S)];checks+=6
 # Translation.
 Q=[[x+F(3,7),y-F(5,11)] for x,y in P]
 assert evaluate(convert(Q))==z;checks+=7
 if len(P)>=3:
  m=len(P)//2
  A,U=parse(evaluate(convert(P[:m+1])));B,V=parse(evaluate(convert(P[m:])))
  assert L==[A[i]+B[i] for i in range(2)] and S==[[U[i][j]+V[i][j]+A[i]*B[j] for j in range(2)] for i in range(2)];checks+=6;composition+=1
bad=[{},dict(points=[]),dict(points=[["0","0"]]*65),dict(points=[["1/0","0"],["0","0"]]),dict(points=[[0,"0"],["0","0"]]),dict(points=[["0"],["0","0"]]),dict(points=[["1000000000","0"],["0","0"]]),dict(points=[["0.1","0"],["0","0"]])]
# A path with 3+ points always has an internal split.
for a in bad:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError(a)
print(json.dumps(dict(cases=len(cases),composition_cases=composition,field_checks=checks,expected_refusals=len(bad),scope="abstract rational polygonal path, no physical/time/prediction interpretation"),sort_keys=True))
