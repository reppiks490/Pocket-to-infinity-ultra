"""Independent direct binomial reference for supplied abstract sequences."""
import sys,pathlib,json,random,math
from fractions import Fraction as F
sys.path.insert(0,str(pathlib.Path(sys.argv[1])))
from differences import evaluate
rng=random.Random(1025);fields=cells=terms=refusals=0
for j in range(72):
 n=64 if j%3==0 else rng.randrange(2,65);k=min(8,n-1) if j%2 else rng.randrange(1,min(n,9))
 v=[F(10**30+i) if j%6==0 else F(rng.randrange(-10**9,10**9),rng.randrange(1,10**9)) for i in range(n)]
 r=evaluate(dict(values=list(map(str,v)),order=k));assert r['declared']==n and r['max_order']==k
 count=0
 for level in range(k+1):
  expected=[sum((F((-1)**(level-i)*math.comb(level,i))*v[pos+i] for i in range(level+1)),F(0)) for pos in range(n-level)]
  x=r['levels'][level];assert list(map(F,x['values']))==expected and x['order']==level and x['count']==len(expected) and x['constant']==(len(set(expected))==1)
  fields+=len(expected)+3;cells+=len(expected);terms+=len(expected)*(level+1);count+=len(expected)
 assert r['total_cells']==count;fields+=3
good=dict(values=['0','1'],order=1)
for bad in [dict(good,order=0),dict(good,order=2),dict(good,order=True),dict(good,values=['0','1/0']),dict(good,values=['0',1]),dict(good,values=['0']*65),dict(good,values=['0','1'*41]),dict(good,values=['0','1e3']),dict(good,extra=1)]:
 try:evaluate(bad)
 except ValueError:refusals+=1
 else:raise AssertionError('expected refusal')
print(json.dumps(dict(workloads=72,level_cells=cells,binomial_terms=terms,field_assertions=fields,refusals=refusals,scope='abstract finite differences on supplied exact values; no forecast or physical interpretation')))
