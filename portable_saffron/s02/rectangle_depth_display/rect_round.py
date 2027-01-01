"""Conserved display shares of abstract rectangle bounding-box depth areas."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from rectangle_coverage import measure,need,unique
PIN='6677e76ccef3f1ea21b66d8e0161a3882619da8dc35e153b0390c5aeec9e8f73'
def fmt(n,k):
 s=str(n).zfill(k+1);return s[:-k]+'.'+s[-k:]if k else s
def report(d):
 need(hashlib.sha256(Path(__file__).with_name('rectangle_coverage.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'data','digits'},'schema');k=d['digits'];need(type(k)is int and 0<=k<=6,'digits')
 a=measure(d['data']);box=F(a['bounding_box']['area']);total=100*10**k;values=[F(r['area'])/box for r in a['depth_areas']];scaled=[v*total for v in values];alloc=[int(x)for x in scaled];remaining=total-sum(alloc);need(0<=remaining<=len(alloc),'balance')
 for i in sorted(range(len(alloc)),key=lambda i:(-(scaled[i]-alloc[i]),i))[:remaining]:alloc[i]+=1
 need(sum(alloc)==total,'conservation')
 return dict(digits=k,total_units=sum(alloc),depths=[dict(r,exact_share=str(v),display=fmt(n,k),display_units=n)for r,v,n in zip(a['depth_areas'],values,alloc)],union_display=fmt(sum(alloc[1:]),k),overlap_display=fmt(sum(alloc[2:]),k),uncovered_display=fmt(alloc[0],k),scope='Percent of abstract bounding box only, depth groups allocated to 100% with lowest-depth tie break. Exact area retained; rounded zero need not mean absent area.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(report(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
