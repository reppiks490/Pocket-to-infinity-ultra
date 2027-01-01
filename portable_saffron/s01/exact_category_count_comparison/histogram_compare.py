"""Exact comparison of explicitly aligned abstract category counts."""
import json,re,sys
from fractions import Fraction as F
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}\Z');C=re.compile(r'(?:0|[1-9][0-9]{0,23})\Z')
def need(c,m):
 if not c:raise ValueError(m)
def count(v):need(type(v)is str and C.fullmatch(v),'nonnegative integer string');return int(v)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def categories(k):
 need(type(k)is list and 1<=len(k)<=128 and all(type(x)is str and ID.fullmatch(x)for x in k) and len(set(k))==len(k),'declared category IDs');return k
def compare(d):
 need(type(d)is dict and set(d)=={'categories','left','right'},'schema');k=categories(d['categories']);a,b=d['left'],d['right'];need(type(a)is dict and type(b)is dict and set(a)==set(b)==set(k),'explicit count required for every category')
 l=[count(a[x])for x in k];r=[count(b[x])for x in k];tl,tr=sum(l),sum(r);need(tl>0 and tr>0,'nonzero totals required');p=[F(x,tl)for x in l];q=[F(x,tr)for x in r];tv=sum(abs(x-y)for x,y in zip(p,q))/2;overlap=sum(min(x,y)for x,y in zip(p,q));lo=sum(min(x,y)for x,y in zip(l,r));hi=sum(max(x,y)for x,y in zip(l,r));need(tv+overlap==1,'share conservation')
 values=set(l+r)
 return dict(left_total=str(tl),right_total=str(tr),raw_overlap=str(lo),raw_union_mass=str(hi),raw_jaccard=str(F(lo,hi)),total_variation=str(tv),share_overlap=str(overlap),float_count_collision=len(set(map(float,values)))<len(values),bins=[dict(id=x,left_count=str(u),right_count=str(v),left_share=str(s),right_share=str(t),count_difference=str(v-u),share_difference=str(t-s))for x,u,v,s,t in zip(k,l,r,p,q)],scope='Explicit aligned abstract count tables, descriptive comparison only; no prediction, probability model, personal classification or real-world decision.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(compare(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
