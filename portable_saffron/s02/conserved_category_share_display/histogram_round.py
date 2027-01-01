"""Conserved decimal share displays for two abstract count tables."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from histogram_compare import compare,need,unique
PIN='e817bde2c76c66db2fb5ba19a75e706ddcccbe92f2d0ae731886e3be338a2d02'
def fmt(n,k):
 s=str(abs(n)).zfill(k+1);return ('-' if n<0 else '')+(s[:-k]+'.'+s[-k:] if k else s)
def allocate(ids,v,total):
 exact=[x*total for x in v];base=[int(x)for x in exact];rem=total-sum(base)
 need(0<=rem<=len(base),'display balance')
 for i in sorted(range(len(ids)),key=lambda i:(-(exact[i]-base[i]),ids[i]))[:rem]:base[i]+=1
 return base
def display(d):
 need(hashlib.sha256(Path(__file__).with_name('histogram_compare.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'data','digits'},'schema');k=d['digits'];need(type(k)is int and 0<=k<=6,'digits');a=compare(d['data']);ids=[b['id']for b in a['bins']];total=100*10**k
 l=allocate(ids,[F(b['left_share'])for b in a['bins']],total);r=allocate(ids,[F(b['right_share'])for b in a['bins']],total)
 rows=[dict(b,left_display=fmt(x,k),right_display=fmt(y,k),difference_display=fmt(y-x,k),difference_units=y-x)for b,x,y in zip(a['bins'],l,r)]
 need(sum(l)==sum(r)==total and sum(b['difference_units']for b in rows)==0,'conservation')
 return dict(digits=k,left_units=sum(l),right_units=sum(r),difference_units=sum(b['difference_units']for b in rows),bins=rows,scope='Both displayed percent vectors conserve 100%; difference is derived from displays and sums zero. Exact shares retained. Lexical ID tie break, not independent rounding or prediction.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(display(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
