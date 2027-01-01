"""Exact finite sequence coefficient product; abstract algebra only."""
import json,re,sys
from fractions import Fraction as F
R=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:/[1-9][0-9]{0,23})?\Z')
def need(c,m):
 if not c:raise ValueError(m)
def rational(v):need(type(v)is str and R.fullmatch(v),'bounded rational string');return F(v)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def product(d):
 need(type(d)is dict and set(d)=={'left','right'},'schema')
 def seq(v):need(type(v)is list and 1<=len(v)<=32,'sequence bounds');return list(map(rational,v))
 a,b=seq(d['left']),seq(d['right']);out=[]
 for k in range(len(a)+len(b)-1):
  terms=[a[i]*b[k-i]for i in range(max(0,k-len(b)+1),min(k+1,len(a)))];v=sum(terms,F(0));mass=sum(map(abs,terms),F(0))
  naive=0.0
  for t in terms:naive+=float(t)
  err=abs(F(naive)-v)
  out.append(dict(index=k,exact=str(v),terms=len(terms),absolute_term_sum=str(mass),cancellation=str(F(0)if not mass else 1-abs(v)/mass),float_error=str(err)if err else None))
 total=sum((F(r['exact'])for r in out),F(0));need(total==sum(a)*sum(b),'conservation')
 return dict(rows=out,left_count=len(a),right_count=len(b),sum=str(total),left_sum=str(sum(a)),right_sum=str(sum(b)),scope='Abstract finite sequence coefficient product; float error uses rounded exact individual terms summed in order; no signal, time, prediction or physical claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(product(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
