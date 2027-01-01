"""Conserved signed decimal display of exact abstract coefficients."""
import hashlib,json,sys
from fractions import Fraction as F
from pathlib import Path
from sequence_product import product,need,unique
PIN='ade677864a888e4278fc1dfa3580204a352fa977a305b1a6a468924a8eb68a28'
def nearest(v,mode):
 if mode=='half_even':return round(v)
 return (1 if v>=0 else -1)*((abs(v)+F(1,2))//1)
def display(d):
 need(hashlib.sha256(Path(__file__).with_name('sequence_product.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'left','right','places','mode'},'schema');p=d['places'];m=d['mode'];need(type(p)is int and 0<=p<=6 and m in ('half_even','half_away'),'display mode/precision')
 a=product({k:d[k]for k in ('left','right')});scale=10**p;v=[F(r['exact'])*scale for r in a['rows']];floors=[x//1 for x in v];target=nearest(sum(v),m);add=target-sum(floors);need(0<=add<=len(v),'conservation');order=sorted(range(len(v)),key=lambda i:(-(v[i]-floors[i]),i));units=floors[:]
 for i in order[:add]:units[i]+=1
 need(sum(units)==target,'conservation')
 return dict(exact=[r['exact']for r in a['rows']],units=units,places=p,mode=m,total_units=target,exact_total=a['sum'],independent_units=[nearest(x,m)for x in v],signed_error=[str(F(u,scale)-x/scale)for u,x in zip(units,v)],scope='Abstract coefficient display only; each value floor or ceiling, rounded total conserved; ties by lower index, not independent rounding.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(display(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
