"""Independent exhaustive toy-state probability enumeration, no external data."""
import random,itertools,math,json,sys
from fractions import Fraction as F
from collections import Counter
rng=random.Random(541)
cases=[]
def add(route,args,result):
 cases.append(dict(route=route,arguments=args,status='EXECUTED' if result is not None else 'REFUSED',result=result))
for i in range(400):
 colors=['red','blue','green'][:2+i%2];seq=colors+[rng.choice(colors) for _ in range(1+i%12)]
 current=rng.choice(colors);steps=1+i%5
 counter=Counter(zip(seq,seq[1:]));rows=[sum(counter[c,d] for d in colors) for c in colors]
 matrix=[[F(counter[c,d],rows[j]) if rows[j] else F(c==d) for d in colors] for j,c in enumerate(colors)]
 dist=[F(0) for _ in colors]
 for path in itertools.product(range(len(colors)),repeat=steps):
  p=F(1);prior=colors.index(current)
  for k in path:p*=matrix[prior][k];prior=k
  dist[prior]+=p
 add('learn.markov',dict(states=seq,current=current,steps=steps),dict(order=colors,transition=[[float(v) for v in r] for r in matrix],distribution=[float(v) for v in dist]))
def fractionrow(n):
 v=[rng.randrange(1,13) for _ in range(n)];return [F(x,sum(v)) for x in v]
# Compare full hidden paths by exact rational products, no dynamic programming.
for i in range(500):
 n=2+i%2;k=2+i%2;t=1+i%6
 initial=fractionrow(n);transition=[fractionrow(n) for _ in range(n)];emission=[fractionrow(k) for _ in range(n)];observed=[rng.randrange(k) for _ in range(t)]
 scored=[]
 for path in itertools.product(range(n),repeat=t):
  p=initial[path[0]]*emission[path[0]][observed[0]]
  for j in range(1,t):p*=transition[path[j-1]][path[j]]*emission[path[j]][observed[j]]
  scored.append((p,path))
 scored.sort(reverse=True)
 # exclude ambiguous near-ties; exact symmetrical ties exercised below
 if len(scored)>1 and abs(float(scored[0][0]-scored[1][0]))<=1e-13*float(scored[0][0]):continue
 p,path=scored[0];add('learn.viterbi',dict(initial=list(map(float,initial)),transition=[list(map(float,r)) for r in transition],emission=[list(map(float,r)) for r in emission],observed=observed),dict(path=list(path),logProbability=math.log(float(p))))
add('learn.markov',dict(states=['red','blue'],current='blue',steps=256),dict(order=['red','blue'],transition=[[0,1],[0,1]],distribution=[0,1]))
add('learn.markov',dict(states=['red']*4096,current='red',steps=256),dict(order=['red'],transition=[[1]],distribution=[1]))
add('learn.viterbi',dict(initial=[.5,.5],transition=[[.5,.5],[.5,.5]],emission=[[.5,.5],[.5,.5]],observed=[0]*10),dict(path=[0]*10,logProbability=20*math.log(.5)))
add('learn.viterbi',dict(initial=[1],transition=[[1]],emission=[[.5,.5]],observed=[1]*2048),dict(path=[0]*2048,logProbability=2048*math.log(.5)))
for route,args in [
 ('learn.markov',dict(states=['red','blue'],current='green',steps=1)),('learn.markov',dict(states=[str(i) for i in range(33)],current='0',steps=1)),('learn.markov',dict(states=['red','blue'],current='red',steps=0)),('learn.markov',dict(states=['red','blue'],current='red',steps=True)),
 ('learn.viterbi',dict(initial=[.4,.4],transition=[[.5,.5],[.5,.5]],emission=[[.5,.5],[.5,.5]],observed=[0])),
 ('learn.viterbi',dict(initial=[1],transition=[[1]],emission=[[1,0]],observed=[1])),
 ('learn.viterbi',dict(initial=[1],transition=[[1]],emission=[[1]],observed=[1])),
 ('learn.viterbi',dict(initial=[1],transition=[[1,0]],emission=[[1]],observed=[0])),
 ('learn.viterbi',dict(initial=[1],transition=[[1]],emission=[[1]],observed=[]))]:
 add(route,args,None)
json.dump(cases,open(sys.argv[1],'w'),allow_nan=False)
