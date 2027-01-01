"""Fixed local differential check, not installed-host parity."""
from fractions import Fraction as F
import json,subprocess
from preimage import interval
def fixed(n,p):
 s=str(abs(n)).zfill(p+1);return ('-' if n<0 else '')+(s[:-p]+'.'+s[-p:] if p else s)
def run():
 data=[]
 for i in range(128):
  p=i%33;n=(-1 if i%2 else 1)*((10**50+i) if i<64 else i-95);m='half_even' if i%4<2 else 'half_up';d=fixed(n,p);r=interval(d,p,m);a,b=F(r['lower']),F(r['upper']);ep=F(1,10**(p+2));points=[a-ep,a,a+ep,(a+b)/2,b-ep,b,b+ep]
  data.append(dict(display=d,places=p,mode=m,bounds=[str(a),str(b)],probes=[dict(value=str(x),inside=(x>a or x==a and r['lower_closed']) and (x<b or x==b and r['upper_closed']),tie=x in (a,b)) for x in points]))
 raw=json.dumps(data,separators=(',',':')).encode();p=subprocess.run(['node','check.mjs'],input=raw,capture_output=True,check=True,timeout=15);r=json.loads(p.stdout)
 assert r['labels']==128 and r['probes']==896 and r['ties']==256 and r['mismatches']==0 and r['naive_number_collapsed_intervals']>0,r
 data[0]['probes'][0]['inside']=True
 q=subprocess.run(['node','check.mjs'],input=json.dumps(data).encode(),capture_output=True,timeout=15);assert q.returncode!=0
 r['altered_membership_detected']=True;r['scope']='Local Python rational preimages vs independent Node BigInt rounding membership; no installed host.'
 return r
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
