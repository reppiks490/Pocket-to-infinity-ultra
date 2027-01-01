"""Exact static palette, label and responsive source checks; not actual render."""
from html.parser import HTMLParser
from pathlib import Path
import hashlib,json,re
h=Path(__file__).with_name('example.html').read_bytes()
assert hashlib.sha256(h).hexdigest()=='9132f93e718f42b4e003eebb6d24ba682af923655a85fbdbcdc2ed219cbde11c'
s=h.decode()
def lum(c):
 rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
 return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),rgb))
def ratio(a,b):
 x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
pairs=[('body','#17263a','#eaf0f5',4.5),('header','#ffffff','#17263a',4.5),('card','#17263a','#ffffff',4.5),('label','#34455b','#ffffff',4.5),('state heading','#124b60','#ffffff',4.5),('allocated bar','#245a80','#dce6ed',3),('actual bar','#08735c','#dce6ed',3),('track border','#536a7d','#dce6ed',3)]
out=[]
for role,a,b,th in pairs:
 r=ratio(a,b);assert r>=th,(role,r);out.append(dict(role=role,ratio=round(r,6),threshold=th))
assert ratio('#aaaaaa','#ffffff')<4.5
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.refs=[];self.dt=0;self.dd=0;self.cards=0;self.bars=0;self.head=[];self.active=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:assert a['id'] not in self.ids;self.ids.add(a['id'])
  if 'aria-labelledby' in a:self.refs.append(a['aria-labelledby'])
  if tag=='dt':self.dt+=1
  if tag=='dd':self.dd+=1
  if tag=='article':self.cards+=1
  if a.get('class')=='track':assert a.get('aria-hidden')=='true';self.bars+=1
  if tag in ('h1','h2','h3'):self.head.append(tag)
  if tag in ('script','iframe','object','embed'):self.active.append(tag)
q=Scan();q.feed(s);assert q.dt==q.dd and set(q.refs)<=q.ids and q.head.count('h1')==1 and q.cards==q.head.count('h3') and not q.active
assert 'overflow-wrap:anywhere' in s and 'minmax(min(100%,16rem),1fr)' in s and 'name="viewport"' in s and not re.search(r'animation\s*:|transition\s*:',s)
assert 'Not observed' in s
print(json.dumps(dict(pairs=out,negative=round(ratio('#aaaaaa','#ffffff'),6),cards=q.cards,paired_terms=q.dt,aria_hidden_tracks=q.bars,labelled_sections=len(q.refs),source_reflow=True,active_elements=q.active,actual_browser='NOT_RUN',screen_reader='NOT_RUN'),indent=2,sort_keys=True))
