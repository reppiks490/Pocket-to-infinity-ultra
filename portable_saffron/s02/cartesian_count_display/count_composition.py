"""Exact finite Cartesian sum counts, ordinary synthetic descriptive arithmetic."""
import json,sys,re
from fractions import Fraction as F
from collections import defaultdict
INT=re.compile(r'-?(?:0|[1-9][0-9]{0,18})\Z');COUNT=re.compile(r'(?:0|[1-9][0-9]{0,12})\Z')
def need(c,m):
 if not c:raise ValueError(m)
def integer(v):need(type(v)is str and INT.fullmatch(v),'bounded integer string');return int(v)
def count(v):need(type(v)is str and COUNT.fullmatch(v) and int(v)<=10**12,'bounded nonnegative count');return int(v)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def side(a):
 need(type(a)is list and 1<=len(a)<=32,'side size');d={}
 for row in a:
  need(type(row)is dict and set(row)=={'value','count'},'bin schema');v,n=integer(row['value']),count(row['count']);need(v not in d,'duplicate value');d[v]=n
 need(sum(d.values())>0,'zero total');return d
def stats(d):
 total=sum(d.values());mean=F(sum(v*n for v,n in d.items()),total);var=sum(n*(v-mean)**2 for v,n in d.items())/total
 return total,mean,var
def compose(d):
 need(type(d)is dict and set(d)=={'left','right'},'schema');a,b=side(d['left']),side(d['right']);out=defaultdict(int)
 for x,n in a.items():
  for y,m in b.items():
   if n and m:out[x+y]+=n*m
 ta,ma,va=stats(a);tb,mb,vb=stats(b);t,mu,var=stats(out)
 need(t==ta*tb and mu==ma+mb and var==va+vb,'conservation')
 def collide(a):return len({float(x) for x in a})<len(a)
 cum=0;bins=[]
 for x,n in sorted(out.items()):
  cum+=n;bins.append(dict(value=str(x),count=str(n),fraction=str(F(n,t)),cumulative_fraction=str(F(cum,t))))
 return dict(total=str(t),left_total=str(ta),right_total=str(tb),mean=str(mu),variance=str(var),left_zero_bins=sum(n==0 for n in a.values()),right_zero_bins=sum(n==0 for n in b.values()),left_float_value_collision=collide(a),right_float_value_collision=collide(b),bins=bins,scope='Cartesian combinations of declared finite counts only; no real-world independence, prediction, gaming or financial claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');print(json.dumps(compose(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
