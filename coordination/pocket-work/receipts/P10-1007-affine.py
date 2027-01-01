"""Independent synthetic 2D abstract layout arithmetic reference."""
import sys,pathlib,json,random
from fractions import Fraction as F
sys.path.insert(0,str(pathlib.Path(sys.argv[1])))
from affine import evaluate
rng=random.Random(1007);fields=points=singular=refusals=0
for j in range(72):
 a,b,c,d,t,u=[F(rng.randint(-15,15),rng.randint(1,17)) for _ in range(6)]
 if j%6==0:c,d=a*2,b*2
 determinant=a*d-b*c
 p=[(F(rng.randint(-100,100),rng.randint(1,19)),F(rng.randint(-100,100),rng.randint(1,23))) for _ in range(64)]
 r=evaluate(dict(matrix=[[str(a),str(b),str(t)],[str(c),str(d),str(u)]],points=[list(map(str,x)) for x in p]))
 assert F(r['determinant'])==determinant
 assert r['orientation']==('preserved' if determinant>0 else 'reversed' if determinant<0 else 'collapsed')
 if determinant==0:
  assert r['inverse'] is None;singular+=1
 else: inv=[[F(v) for v in row] for row in r['inverse']]
 for (x,y),(X,Y) in zip(p,r['transformed']):
  assert F(X)-t==a*x+b*y and F(Y)-u==c*x+d*y
  if determinant:
   assert inv[0][0]*F(X)+inv[0][1]*F(Y)+inv[0][2]==x
   assert inv[1][0]*F(X)+inv[1][1]*F(Y)+inv[1][2]==y
   fields+=2
  fields+=2;points+=1
 fields+=2
good=dict(matrix=[['1','0','0'],['0','1','0']],points=[['0','1']])
for bad in [dict(good,points=[]),dict(good,points=[['0','1']]*65),dict(good,points=[[True,'1']]),dict(good,matrix=[['1','0'],['0','1']]),dict(good,matrix=[['1/0','0','0'],['0','1','0']]),dict(good,points=[['1e3','0']]),dict(good,points=[['1'*101,'0']]),dict(good,extra=1),dict(good,points=[['0','0','0']])]:
 try:evaluate(bad)
 except ValueError:refusals+=1
 else:raise AssertionError('expected refusal')
print(json.dumps(dict(workloads=72,points=points,field_assertions=fields,singular=singular,refusals=refusals,scope='abstract layout coordinates only, pure evaluator')))
