import hashlib,json,re
from pathlib import Path
from html.parser import HTMLParser
raw=Path('example.html').read_bytes();assert hashlib.sha256(raw).hexdigest()=='9e94b318f9b41228ba3c4934d4955ff850275edaed60f069f39452f0e724d601'
h=raw.decode()
def lum(c):
 rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
 return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),rgb))
def contrast(a,b):
 x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
pairs=[('body','#17263a','#eaf0f5',4.5),('header','#ffffff','#17263a',4.5),('text','#17263a','#ffffff',4.5),('label','#34455b','#ffffff',4.5),('line','#126654','#f4f7fa',3),('gap outline against plot','#34455b','#f4f7fa',3),('gap outline against fill','#34455b','#dce4ec',3)]
out=[]
for role,a,b,t in pairs:
 val=contrast(a,b);assert val>=t;out.append(dict(role=role,ratio=round(val,6),threshold=t))
old=contrast('#dce4ec','#f4f7fa');assert old<3
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.refs=[];self.gaps=0;self.dt=0;self.dd=0;self.active=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:assert a['id'] not in self.ids;self.ids.add(a['id'])
  self.refs+=a.get('aria-labelledby','').split()
  if 'data-gap' in a:assert a['stroke']=='#34455b' and a['stroke-dasharray']=='4 3';self.gaps+=1
  if tag=='dt':self.dt+=1
  if tag=='dd':self.dd+=1
  if tag in ('script','iframe','object','embed'):self.active.append(tag)
p=Scan();p.feed(h);assert p.dt==p.dd and set(p.refs)<=p.ids and p.gaps==2 and not p.active
assert 'minmax(min(100%,16rem),1fr)' in h and 'overflow-wrap:anywhere' in h and 'name="viewport"' in h
print(json.dumps(dict(old_gap_fill_contrast=round(old,6),corrected_pairs=out,gaps_dashed=p.gaps,paired_terms=p.dt,valid_label_targets=len(p.refs),geometry_replay='unchanged',actual_browser='NOT_RUN',screen_reader='NOT_RUN'),indent=2,sort_keys=True))
