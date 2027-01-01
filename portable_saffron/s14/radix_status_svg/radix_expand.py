"""Bounded exact recurring rational representation of ordinary numbers."""
import json,sys,hashlib
from fractions import Fraction as F
from pathlib import Path
from radix_round import rational,radix_int,DIGITS,need,unique
PIN='48b1692703e3bf4f4687470e86fb343a20db288d71a2f10545a0f2c7bd2be480'
def expand(d):
 need(hashlib.sha256(Path(__file__).with_name('radix_round.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'value','base','max_digits'},'schema');v=rational(d['value']);b=d['base'];limit=d['max_digits'];need(type(b)is int and 2<=b<=36 and type(limit)is int and 1<=limit<=128,'bounds')
 integer,r=divmod(abs(v.numerator),v.denominator);rem={};digits=[];prefix=integer
 while r and r not in rem and len(digits)<limit:
  rem[r]=len(digits);q,r=divmod(r*b,v.denominator);digits.append(DIGITS[q]);prefix=prefix*b+q
 s=''.join(digits);start=rem.get(r)if r else None
 status='terminating'if not r else 'repeating'if start is not None else 'truncated'
 non=s if status=='terminating' else s[:start]if status=='repeating'else None;rep=s[start:]if status=='repeating'else None
 sign='-'if v<0 else '';whole=radix_int(integer,b);text=sign+whole
 if status=='repeating':text+='.'+non+'('+rep+')'
 elif s:text+='.'+s+('…'if status=='truncated'else '')
 trunc=F(prefix,b**len(s))*(-1 if v<0 else 1)
 return dict(raw=d['value'],exact=str(v),base=b,max_digits=limit,status=status,integer=whole,sign=sign,digits=s,nonrepeating=non,repeat=rep,text=text,truncated_value=str(trunc),error=str(v-trunc),error_bound=str(F(1,b**len(s)))if r else '0',remaining_numerator=str(r),denominator=str(v.denominator),scope='Ordinary abstract numeric representation. Recurrence certified only when a remainder repeats within the bound; truncated suffix unknown. Error exact original minus finite prefix.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(expand(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
