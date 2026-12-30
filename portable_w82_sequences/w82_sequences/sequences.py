"""Bounded abstract sequence probability calculations. No external data or models."""
import math
from .core import route,need,arr,num,integer,text
LABEL=text(96); PROB=arr(num(0,1),32)

@route('learn.markov','Forecast state probabilities from an event sequence',dict(states=arr(LABEL,4096,2),current=LABEL,steps=integer(1,256)),'order:ss transition:a distribution:ns',dict(states=['low','low','high','low','high'],current='low',steps=3),dict(order=['low','high']))
def markov(states,current,steps):
 order=list(dict.fromkeys(states));need(len(order)<=32 and current in order,'Use an observed current state and at most 32 distinct states')
 counts=[[0]*len(order) for _ in order]
 for a,b in zip(states,states[1:]):counts[order.index(a)][order.index(b)]+=1
 transition=[[x/sum(row) for x in row] if sum(row) else [int(i==j) for j in range(len(order))] for i,row in enumerate(counts)]
 dist=[int(s==current) for s in order]
 for _ in range(steps):dist=[sum(a*b for a,b in zip(c,dist)) for c in zip(*transition)]
 return dict(order=order,transition=transition,distribution=dist)

@route('learn.viterbi','Infer the most probable hidden state path',dict(initial=PROB,transition=arr(PROB,32),emission=arr(PROB,32),observed=arr(integer(0,31),2048)),'path:is logProbability:n',dict(initial=[.5,.5],transition=[[.8,.2],[.3,.7]],emission=[[.7,.3],[.1,.9]],observed=[0,1,1,0]),dict(path=[0,0,0,0]))
def viterbi(initial,transition,emission,observed):
 n=len(initial);need(len(transition)==len(emission)==n and all(len(r)==n for r in transition) and all(len(r)==len(emission[0]) for r in emission) and max(observed)<len(emission[0]),'Check state and observation counts')
 need(all(abs(sum(row)-1)<1e-9 for row in [initial,*transition,*emission]),'Each probability row must sum to one')
 log=lambda x:math.log(x) if x else -math.inf
 scores=[log(v)+log(emission[i][observed[0]]) for i,v in enumerate(initial)];previous=[]
 for o in observed[1:]:
  new=[];back=[]
  for i in range(n):
   paths=[s+log(transition[j][i]) for j,s in enumerate(scores)];k=paths.index(max(paths));back.append(k);new.append(paths[k]+log(emission[i][o]))
  previous.append(back);scores=new
 k=scores.index(max(scores));value=scores[k];need(math.isfinite(value),'No possible path');path=[k]
 for back in reversed(previous):path.append(back[path[-1]])
 return dict(path=path[::-1],logProbability=value)
