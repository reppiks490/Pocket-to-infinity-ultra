"""Strict literal finite/repeating ordinary radix numeral parser."""
import json,re,sys
from fractions import Fraction as F
R=re.compile(r'(-?)([0-9A-Z]+)(?:\.([0-9A-Z]*)(?:\(([0-9A-Z]+)\))?)?\Z')
def need(c,m):
 if not c:raise ValueError(m)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def parse(d):
 need(type(d)is dict and set(d)=={'text','base'},'schema');s=d['text'];b=d['base'];need(type(b)is int and 2<=b<=36 and type(s)is str and 1<=len(s)<=256,'bounds');m=R.fullmatch(s);need(m,'literal ASCII numeral, no truncation markers')
 sign,a,c,r=m.groups();need(c is None or bool(c)or bool(r),'empty fractional part');c=c or '';r=r or ''
 def digit(x):return int(x,b)if x else 0
 v=F(digit(a))+F(digit(c),b**len(c))
 if r:v+=F(digit(r),b**len(c)*(b**len(r)-1))
 if sign:v=-v
 return dict(raw=s,base=b,exact=str(v),form='repeating'if r else 'finite',integer_digits=a,nonrepeating=c,repeat=r or None,scope='Literal ordinary number representation. ASCII uppercase only, no normalization, no expression evaluation; truncated prefix refused. Nonminimal repetition accepted as equal rational value.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(parse(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
