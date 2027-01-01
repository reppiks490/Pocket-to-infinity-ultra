"""Typed batch completeness and exact radix representation composition."""
import json,sys,re,hashlib
from pathlib import Path
from fractions import Fraction as F
from radix_round import rational,round_value,need,unique
from radix_expand import expand
PINS={'radix_round.py':'48b1692703e3bf4f4687470e86fb343a20db288d71a2f10545a0f2c7bd2be480','radix_expand.py':'884181916e8a1ddaba4f89bb6da6ac1b638c82c8d635c166a12e5628c308e85b'}
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}\Z')
def audit(d):
 for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
 need(type(d)is dict and set(d)=={'rows','base','max_digits','places','mode'},'schema');b=d['base'];n=d['max_digits'];p=d['places'];m=d['mode'];need(type(b)is int and 2<=b<=36 and type(n)is int and 1<=n<=128 and type(p)is int and 0<=p<=32 and m in ('half_even','half_away'),'settings');v=d['rows'];need(type(v)is list and 1<=len(v)<=64,'row bounds')
 states=dict.fromkeys(('absent','null','blank','invalid','observed'),0);counts=dict.fromkeys(('terminating','repeating','truncated'),0);rows=[];ids=set()
 for r in v:
  need(type(r)is dict and 'id'in r and set(r)<={'id','value'},'row schema');i=r['id'];need(type(i)is str and ID.fullmatch(i)and i not in ids,'id');ids.add(i);row=dict(id=i,expansion=None,rounding=None)
  if 'value'not in r:s='absent'
  else:
   x=r['value'];row['raw']=x
   if x is None:s='null'
   elif type(x)is str and not x.strip():s='blank'
   else:
    try:rational(x)
    except ValueError:s='invalid'
    else:
     s='observed';row['expansion']=expand(dict(value=x,base=b,max_digits=n));row['rounding']=round_value(dict(value=x,base=b,places=p,mode=m));counts[row['expansion']['status']]+=1
  row['state']=s;states[s]+=1;rows.append(row)
 obs=states['observed'];need(sum(counts.values())==obs,'coverage')
 return dict(rows=rows,base=b,max_digits=n,places=p,mode=m,declared=len(v),observed=obs,coverage=str(F(obs,len(v))),state_counts=states,expansion_counts=counts,status='complete'if obs==len(v)else 'unknown_incomplete',scope='Ordinary abstract numeric formatting. Missing and invalid entries remain uncomputed; truncated is a valid observed input with unresolved cycle at requested bound.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
