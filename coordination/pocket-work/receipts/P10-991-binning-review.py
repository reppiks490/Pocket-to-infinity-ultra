"""Independent exact explicit rational bin membership reference."""
import sys,pathlib,json,random
from fractions import Fraction as F
from collections import Counter
sys.path.insert(0,str(pathlib.Path(sys.argv[1])))
from binning import evaluate
rng=random.Random(991);fields=points=checks=neg=0
for j in range(72):
 n=64 if j%3==0 else rng.randrange(1,64);d=10**20+7 if j%2 else 3+j;off=10**18 if j%4==0 else 0
 e=[F(off*d+i*3,d) for i in range(n+1)]
 vals=[e[0]-F(1,d),e[-1]+F(1,d),e[0],e[-1]]+[F(off*d+rng.randrange(-1,3*n+2),d) for _ in range(60)]
 r=evaluate(dict(edges=list(map(str,e)),values=list(map(str,vals))))
 ref=[]
 for x in vals:
  if x<e[0]:ref.append("below")
  elif x>e[-1]:ref.append("above")
  else:
   match=[i for i,(a,b) in enumerate(zip(e,e[1:])) if a<=x<b or (i==n-1 and x==b)]
   assert len(match)==1;ref.append(match[0]);checks+=n
  points+=1
 c=Counter(ref);assert r["assignments"]==ref and r["counts"]==[c[i] for i in range(n)]
 assert r["below"]==c["below"] and r["above"]==c["above"] and r["declared"]==64 and r["in_range"]+r["below"]+r["above"]==64 and r["boundary"]=="left_closed_right_open_last_closed"
 assert list(map(F,r["edges"]))==e and list(map(F,r["values"]))==vals
 fields+=64+n+7
p=dict(edges=["0","1"],values=["0"])
for bad in [dict(p,edges=["0","0"]),dict(p,edges=["2","1"]),dict(p,edges=["0"]),dict(p,edges=[str(i) for i in range(66)]),dict(p,values=[]),dict(p,values=["0"]*65),dict(p,values=[False]),dict(p,values=["1/0"]),dict(p,values=["1"*101]),dict(p,extra=True)]:
 try:evaluate(bad)
 except ValueError:neg+=1
 else:raise AssertionError("expected refusal")
print(json.dumps(dict(workloads=72,values=points,linear_membership_checks=checks,field_assertions=fields,refusals=neg,scope="abstract rational binning; pure evaluator only")))
