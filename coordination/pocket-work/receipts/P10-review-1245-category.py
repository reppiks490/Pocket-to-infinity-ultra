"""Independent discrete rational grid oracle for abstract categorical partition."""
import random,json
from fractions import Fraction as F
from category_partition import evaluate,load
rng=random.Random(1245);checks=pos=neg=0
labels="abc"
def make(k):
 vals=[None if rng.randrange(4)==0 else rng.choice(labels) for _ in range(k)]
 runs=[];i=0
 while i<k:
  j=i+1
  while j<k and vals[j]==vals[i]:j+=1
  if vals[i] is not None:runs.append(dict(start=str(F(i,7)),end=str(F(j,7)),label=vals[i]))
  i=j
 rng.shuffle(runs)
 return vals,runs
def classify(a,b):
 if a is None:return "neither" if b is None else "right_only"
 if b is None:return "left_only"
 return "both_match" if a==b else "both_differ"
for i in range(240):
 k=rng.randint(1,32);a,ar=make(k);b,br=make(k);o={"domain":["0",str(F(k,7))],"left":ar,"right":br}
 v=evaluate(o);cats={x["id"]:F(x["length"]) for x in v["categories"]};expected={c:F(0) for c in ("both_match","both_differ","left_only","right_only","neither")}
 for x,y in zip(a,b):expected[classify(x,y)]+=F(1,7)
 assert cats==expected;checks+=5
 joint=expected["both_match"]+expected["both_differ"]
 assert F(v["joint_known_length"])==joint and v["match_fraction_given_joint"]==(str(expected["both_match"]/joint) if joint else None);checks+=2
 assert sum(cats.values())==F(k,7);checks+=1
 for j,(x,y) in enumerate(zip(a,b)):
  m=F(2*j+1,14)
  seg=[s for s in v["segments"] if F(s["start"])<=m<F(s["end"])]
  assert len(seg)==1 and seg[0]["left"]==x and seg[0]["right"]==y and seg[0]["category"]==classify(x,y);checks+=4
 pos+=1
for bad in [{"domain":["0","1"],"left":[{"start":"0","end":"1","label":"a"}]*2,"right":[]},{"domain":["0","1"],"left":[{"start":"0","end":"2","label":"a"}],"right":[]},{"domain":["0","0"],"left":[],"right":[]},{"domain":["0","1"],"left":[{"start":"0","end":"1","label":""}],"right":[]},{"domain":["0","1"],"left":[{"start":"0","end":"1","label":"a","extra":0}],"right":[]},{"domain":["0","1"],"left":[{"start":"0","end":"1","label":"a"}]*33,"right":[]}]:
 try:evaluate(bad)
 except ValueError:neg+=1
 else:raise AssertionError("unexpected acceptance")
try:load('{"domain":[],"domain":[]}')
except ValueError:neg+=1
else:raise AssertionError("duplicate accepted")
print(json.dumps(dict(positive=pos,refusals=neg,field_checks=checks,scope="abstract rational category partitions")))
