"""Exact descriptive CDF distance on supplied abstract scalar coordinates."""
from fractions import Fraction as F
import re,json,sys
def literal(x):
 if not isinstance(x,str) or len(x)>24 or not re.fullmatch(r'[+-]?[0-9]+(?:/[0-9]+|\.[0-9]+)?',x):raise ValueError('invalid rational literal')
 try:return F(x)
 except (ValueError,ZeroDivisionError):raise ValueError('invalid rational') from None
def measure(rows):
 rows=sorted(rows);ta=sum((a for _,a,_ in rows),F(0));tb=sum((b for _,_,b in rows),F(0));defined=bool(ta and tb)
 ca=cb=area=ks=F(0);out=[]
 for i,(x,a,b) in enumerate(rows):
  d=pa=pb=width=part=None
  if i+1<len(rows):width=rows[i+1][0]-x
  if defined:
   ca+=a/ta;cb+=b/tb;pa=ca;pb=cb;d=ca-cb;ks=max(ks,abs(d))
   if width is not None:part=abs(d)*width;area+=part
  def fmt(v):return str(v) if v is not None else None
  out.append(dict(point=str(x),a=str(a),b=str(b),cdf_a=fmt(pa),cdf_b=fmt(pb),difference=fmt(d),next_width=fmt(width),area=fmt(part)))
 return dict(count=len(rows),total_a=str(ta),total_b=str(tb),status='defined' if defined else 'undefined_zero_total',cdf_area=str(area) if defined else None,max_cdf_difference=str(ks) if defined else None,rows=out)
def evaluate(o):
 if not isinstance(o,dict) or set(o)!={'items'} or not isinstance(o['items'],list) or not 1<=len(o['items'])<=64:raise ValueError('expected 1..64 aligned items')
 rows=[];seen=set()
 for row in o['items']:
  if not isinstance(row,dict) or set(row)!={'point','a','b'}:raise ValueError('invalid row')
  x,a,b=(literal(row[k]) for k in ('point','a','b'))
  if x in seen or min(a,b)<0:raise ValueError('duplicate point or negative weight')
  seen.add(x);rows.append((x,a,b))
 return measure(rows)
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('input too large')
  print(json.dumps(evaluate(json.loads(raw)),sort_keys=True))
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
