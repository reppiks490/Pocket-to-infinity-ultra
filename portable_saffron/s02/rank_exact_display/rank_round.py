"""Exact rounded tau-b root and conserved five-class percentages."""
import json,sys,hashlib,math
from fractions import Fraction as F
from pathlib import Path
from rank_compare import compare,need,unique,KINDS
PIN='f495363473b360717db55c954272e1283f92715b3eb97d62cf8406f14f081c62'
def root_units(sq,sign,p,mode):
 need(isinstance(sq,F)and 0<=sq<=1 and type(sign)is int and sign in (-1,0,1)and (sign==0)==(sq==0)and type(p)is int and 0<=p<=6 and mode in ('half_even','half_away'),'root schema')
 z=sq*10**(2*p);lo=math.isqrt(z.numerator//z.denominator);mid=F((2*lo+1)**2,4);inc=z>mid or (z==mid and (mode=='half_away'or lo%2==1));return sign*(lo+int(inc))
def display(d):
 need(hashlib.sha256(Path(__file__).with_name('rank_compare.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'items','places','mode'},'schema');p=d['places'];m=d['mode'];need(type(p)is int and 0<=p<=6 and m in ('half_even','half_away'),'display precision/mode');a=compare({'items':d['items']});target=100*10**p;v=[F(a['counts'][k]*target,a['pairs'])for k in KINDS];u=[x//1 for x in v];order=sorted(range(len(v)),key=lambda i:(-(v[i]-u[i]),i))
 for i in order[:target-sum(u)]:u[i]+=1
 need(sum(u)==target,'display conservation')
 return dict(counts=a['counts'],pairs=a['pairs'],percent_units=dict(zip(KINDS,u)),percent_exact={k:str(F(100*a['counts'][k],a['pairs']))for k in KINDS},places=p,mode=m,tau_b_sign=a['tau_b_sign'],tau_b_squared=a['tau_b_squared'],tau_b_units=root_units(F(a['tau_b_squared']),a['tau_b_sign'],p,m)if a['tau_b_squared']is not None else None,scope='Abstract pair display. Root rounded via exact integer comparison, percentage total conserved; fixed category tie order. No human ranking or inference.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(display(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
