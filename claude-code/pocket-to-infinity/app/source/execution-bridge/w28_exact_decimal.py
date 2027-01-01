"""Exact base-10 string arithmetic, no floating-point rounding or external actions."""
import re
from w14_data_audit import fields,integer
PATTERN=r'-?(?:0|[1-9][0-9]{0,8})(?:[.][0-9]{1,6})?'
def read(v,reported=False):
 if not isinstance(v,str) or not re.fullmatch(PATTERN.replace("{0,8}","{0,9}") if reported else PATTERN,v):raise ValueError('decimal format')
 negative=v.startswith('-');v=v[1:] if negative else v;whole,_,frac=v.partition('.');n=int(whole+frac);return (-n if negative else n),len(frac)
def fmt(n,scale):
 sign='-' if n<0 else '';s=str(abs(n));s=s.zfill(scale+1);return sign+(s[:-scale]+'.'+s[-scale:] if scale else s)
def seq(v):
 if not isinstance(v,list) or not 1<=len(v)<=1000:raise ValueError('values')
 return [read(x) for x in v]
def sum_exact(a):
 fields(a,['values']);xs=seq(a['values']);scale=max(s for _,s in xs);total=sum(n*10**(scale-s) for n,s in xs);return {'count':len(xs),'scale':scale,'sum':fmt(total,scale),'scope':'EXACT_BASE10_DECIMAL_STRINGS_NO_FLOATING_POINT'}
def rounded(n,s,scale,mode):
 if s<=scale:return n*10**(scale-s)
 d=10**(s-scale);q,r=divmod(abs(n),d)
 if mode!='toward_zero' and (2*r>d or (2*r==d and (mode=='half_away' or q%2))):q+=1
 return -q if n<0 else q
def rounding_audit(a):
 fields(a,['values','reported','scale','mode','limit']);x=seq(a['values']);reported=a['reported'];scale=integer(a['scale'],0,6);limit=integer(a['limit'],1,100);mode=a['mode']
 if mode not in ('half_even','half_away','toward_zero') or not isinstance(reported,list) or len(reported)!=len(x):raise ValueError('audit shape')
 issues=[]
 for i,((n,s),r) in enumerate(zip(x,reported)):
  p,rs=read(r,True)
  if rs!=scale or fmt(p,rs)!=r:raise ValueError('reported format requires canonical target scale')
  q=rounded(n,s,scale,mode)
  if q!=p:issues.append({'index':i,'expected':fmt(q,scale),'reported':r,'difference_units':str(p-q)})
 return {'count':len(x),'scale':scale,'mode':mode,'mismatch_count':len(issues),'mismatches':issues[:limit],'truncated':len(issues)>limit,'valid':not issues,'scope':'EXACT_ROUNDING_AUDIT_REPORTED_MINUS_EXPECTED_UNITS_NO_FINANCIAL_ADVICE'}
