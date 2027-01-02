from squarefree import evaluate
from fractions import Fraction as F
import random,json,hashlib
r=random.Random(105098)
def conv(a,b):return [sum((a[i]*b[k-i] for i in range(len(a)) if 0<=k-i<len(b)),F(0)) for k in range(len(a)+len(b)-1)]
components=degrees=quadratics=0
for k in range(384):
 pool=[[F(-x,2),F(1)] for x in (-5,-3,-1,1,3,5)]+[[F(j),F(0),F(1)] for j in (1,2,3,5)]
 r.shuffle(pool);p=[F(1)];g={};left=8
 for q in pool:
  deg=len(q)-1
  if left<deg or r.randrange(3)==0:continue
  mult=r.randrange(1,min(3,left//deg)+1)
  left-=mult*deg;g[mult]=conv(g.get(mult,[F(1)]),q);components+=1
  quadratics+=deg==2
  for _ in range(mult):p=conv(p,q)
 scale=F(r.choice([-5,-3,1,2,5]),r.randrange(1,6));p=[v*scale for v in p];degree=len(p)-1;degrees+=degree
 if len(p)<9 and k%2:p=p+[F(0)]
 z=evaluate(dict(coefficients_ascending=list(map(str,p))))
 assert z["degree"]==degree and F(z["leading_coefficient"])==scale
 actual={x["multiplicity"]:list(map(F,x["coefficients_ascending"])) for x in z["factors"]};assert actual==g
 restored=[scale]
 for m,q in actual.items():
  for _ in range(m):restored=conv(restored,q)
 assert restored==p[:degree+1]
bad=[{},dict(coefficients_ascending=[]),dict(coefficients_ascending=["0","0"]),dict(coefficients_ascending=["1"]*10),dict(coefficients_ascending=[True]),dict(coefficients_ascending=["1/0"]),dict(coefficients_ascending=["1000000000"]),dict(coefficients_ascending=["1"],extra=True)]
for a in bad:
 try:evaluate(a)
 except ValueError:continue
 raise AssertionError("invalid accepted")
print(json.dumps(dict(polynomials=384,components=components,quadratics=quadratics,total_degrees=degrees,refusals=len(bad),source_sha256=hashlib.sha256(open("squarefree.py","rb").read()).hexdigest(),test_sha256=hashlib.sha256(open("test_squarefree.py","rb").read()).hexdigest())))
