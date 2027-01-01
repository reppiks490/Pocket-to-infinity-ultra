"""Independent abstract interval arithmetic lattice reference."""
import itertools,random,json,sys,pathlib,hashlib,operator
from fractions import Fraction as F
sys.path.insert(0,str(pathlib.Path(sys.argv[1])))
from bounds import evaluate
rng=random.Random(956);count=points=fields=undefined=ref=0
ops={"add":operator.add,"subtract":operator.sub,"multiply":operator.mul,"divide":operator.truediv}
for j in range(96):
 a,b=sorted(rng.sample(range(-12,13),2));c,d=sorted(rng.sample(range(-12,13),2));den=j%7+1
 left=[str(F(x,den)) for x in (a,b)];right=[str(F(x,den)) for x in (c,d)]
 for op,f in ops.items():
  r=evaluate(dict(op=op,left=left,right=right));count+=1
  assert r["left"]==left and r["right"]==right and r["op"]==op and r["assumption"]=="independent_set_membership";fields+=4
  if op=="divide" and c<=0<=d:
   assert r["status"]=="undefined_possible_zero" and r["bounds"] is None and r["width"] is None;undefined+=1;fields+=3;continue
  vals=[f(F(x,den),F(y,den)) for x,y in itertools.product(range(a,b+1),range(c,d+1))];points+=len(vals)
  lo,hi=min(vals),max(vals)
  assert r["status"]=="bounded" and r["bounds"]==[str(lo),str(hi)] and r["width"]==str(hi-lo);fields+=3
p=dict(op="add",left=["1","2"],right=["3","4"])
for bad in [dict(p,extra=1),dict(p,left=[]),dict(p,left=["3","2"]),dict(p,right=["1/0","2"]),dict(p,right=["1e-2","2"]),dict(p,left=[1,"2"]),dict(p,op="log"),dict(p,left=["1"*101,"2"]),dict(p,right=["NaN","2"])]:
 try:evaluate(bad)
 except ValueError:ref+=1
 else:raise AssertionError("expected refusal")
print(json.dumps(dict(workloads=96,operations=count,reference_points=points,field_assertions=fields,undefined=undefined,refusals=ref,scope="abstract independent sets only; standalone JSON duplicate key behavior not qualified")))
