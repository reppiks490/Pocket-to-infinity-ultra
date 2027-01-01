"""Exact independent-cell rounding diagnostics on abstract tables."""
import json,sys,re
from fractions import Fraction as F
R=re.compile(r'(?:0|[1-9][0-9]{0,23})(?:/[1-9][0-9]{0,23})?\Z')
def need(c,m):
 if not c:raise ValueError(m)
def parse(v):need(type(v)is str and R.fullmatch(v),'bounded nonnegative rational string');return F(v)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def nearest(v,m):
 n,rem=divmod(v.numerator,v.denominator);return n+int(2*rem>v.denominator or (2*rem==v.denominator and (m=='half_up' or n%2)))
def diagnose(d):
 need(type(d)is dict and set(d)=={'matrix','mode'},'schema');a=d['matrix'];mode=d['mode'];need(mode in ('half_even','half_up'),'mode')
 need(type(a)is list and 1<=len(a)<=8 and type(a[0])is list and 1<=len(a[0])<=8,'dimensions');m=len(a[0]);need(all(type(r)is list and len(r)==m for r in a),'rectangular');a=[[parse(v) for v in r]for r in a]
 b=[[nearest(v,mode)for v in r]for r in a];rs=[sum(r)for r in a];cs=[sum(r[j]for r in a)for j in range(m)];br=[sum(r)for r in b];bc=[sum(r[j]for r in b)for j in range(m)];values={v for r in a for v in r}
 return dict(mode=mode,exact_rows=list(map(str,rs)),exact_columns=list(map(str,cs)),rounded=[[str(v)for v in r]for r in b],rounded_rows=list(map(str,br)),rounded_columns=list(map(str,bc)),row_errors=[str(x-y)for x,y in zip(br,rs)],column_errors=[str(x-y)for x,y in zip(bc,cs)],exact_total=str(sum(rs)),rounded_total=str(sum(br)),total_error=str(sum(br)-sum(rs)),float_collision=len(set(map(float,values)))<len(values),scope='Independent nearest-cell rounding only; does not conserve margins unless errors happen to vanish. Not an allocation or financial claim.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(diagnose(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
