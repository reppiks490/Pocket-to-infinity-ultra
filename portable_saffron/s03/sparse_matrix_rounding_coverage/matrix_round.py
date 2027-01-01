"""Bounded two-way rounding of ordinary nonnegative rational tables."""
import re,json,sys
from fractions import Fraction as F
from collections import deque
R=re.compile(r'(?:0|[1-9][0-9]{0,23})(?:/[1-9][0-9]{0,23})?\Z');I=re.compile(r'(?:0|[1-9][0-9]{0,25})\Z')
def need(c,m):
 if not c:raise ValueError(m)
def fraction(v):need(type(v)is str and R.fullmatch(v),'nonnegative rational string');return F(v)
def integer(v):need(type(v)is str and I.fullmatch(v),'integer target');return int(v)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def parse(d):
 need(type(d)is dict and set(d)=={'matrix','row_targets','column_targets'},'schema');a=d['matrix'];need(type(a)is list and 1<=len(a)<=8 and type(a[0])is list and 1<=len(a[0])<=8,'dimensions');n,m=len(a),len(a[0]);need(all(type(r)is list and len(r)==m for r in a),'rectangular')
 a=[[fraction(v)for v in r]for r in a];rt,ct=d['row_targets'],d['column_targets'];need(type(rt)is list and len(rt)==n and type(ct)is list and len(ct)==m,'target dimensions');rt=list(map(integer,rt));ct=list(map(integer,ct))
 rs=[sum(r)for r in a];cs=[sum(a[i][j]for i in range(n))for j in range(m)]
 need(all(int(v)<=t<=-(-v.numerator//v.denominator) for v,t in zip(rs,rt)) and all(int(v)<=t<=-(-v.numerator//v.denominator)for v,t in zip(cs,ct)),'target must floor/ceil exact margin')
 need(sum(rt)==sum(ct),'target grand totals disagree');return a,rt,ct,rs,cs
def round_matrix(d):
 a,rt,ct,rs,cs=parse(d);n,m=len(a),len(a[0]);lo=[[int(v)for v in r]for r in a];rr=[rt[i]-sum(lo[i])for i in range(n)];cr=[ct[j]-sum(lo[i][j]for i in range(n))for j in range(m)]
 # Bounded bipartite mathematical matching: one increment per noninteger cell.
 N=n+m+2;S=n+m;T=S+1;cap=[[0]*N for _ in range(N)]
 for i,v in enumerate(rr):cap[S][i]=v
 for j,v in enumerate(cr):cap[n+j][T]=v
 for i in range(n):
  for j in range(m):cap[i][n+j]=int(a[i][j]!=lo[i][j])
 flow=0
 while True:
  prev={S:None};q=deque([S])
  while q and T not in prev:
   u=q.popleft()
   for v in range(N):
    if cap[u][v]>0 and v not in prev:prev[v]=u;q.append(v)
  if T not in prev:break
  v=T
  while v!=S:
   u=prev[v];cap[u][v]-=1;cap[v][u]+=1;v=u
  flow+=1
 out=None;errors=None
 if flow==sum(rr):
  b=[[lo[i][j]+cap[n+j][i]for j in range(m)]for i in range(n)]
  need([sum(r)for r in b]==rt and [sum(b[i][j]for i in range(n))for j in range(m)]==ct,'margin invariant')
  need(all(int(a[i][j])<=b[i][j]<=-(-a[i][j].numerator//a[i][j].denominator)for i in range(n)for j in range(m)),'cell invariant')
  out=[[str(v)for v in r]for r in b];errors=[[str(F(b[i][j])-a[i][j])for j in range(m)]for i in range(n)]
 return dict(status='feasible' if out is not None else 'infeasible',rounded=out,errors=errors,exact_rows=list(map(str,rs)),exact_columns=list(map(str,cs)),row_targets=list(map(str,rt)),column_targets=list(map(str,ct)),grand_total=str(sum(rt)),required_increments=sum(rr),matched_increments=flow,scope='Ordinary abstract table rounding only; deterministic feasible solution, not minimum-error or real-world allocation.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(round_matrix(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
