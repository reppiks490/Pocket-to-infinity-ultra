import hashlib,json
from pathlib import Path
from html.parser import HTMLParser
pins={'example.html':'1eb0fa5f514dcd31d85965cf0c7c85acbd45b05fb37ae971a5f404cae1becc22','valid.html':'cf52316bd6b6605f831f1f6f1ed45dbf00698076c67a1fffeef5e8c0687c3f2e'}
def lum(c):
 rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
 return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),rgb))
def contrast(a,b):
 x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
pairs=[('body','#17263a','#eaf0f5',4.5),('header','#ffffff','#17263a',4.5),('card','#17263a','#ffffff',4.5),('labels','#34455b','#ffffff',4.5),('heading','#126654','#ffffff',4.5),('ring vs plot','#126654','#f4f7fa',3),('ring vs fill','#126654','#d6e8e4',3),('centroid vs fill','#8a3218','#d6e8e4',3),('centroid vs plot','#8a3218','#f4f7fa',3),('vertex vs fill','#17263a','#d6e8e4',3)]
results=[]
for role,a,b,t in pairs:
 r=contrast(a,b);assert r>=t,(role,r);results.append(dict(role=role,ratio=round(r,6),threshold=t))
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.refs=[];self.dt=0;self.dd=0;self.markers=0;self.centroids=0;self.rings=0;self.active=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if 'id' in d:assert d['id'] not in self.ids;self.ids.add(d['id'])
  self.refs+=d.get('aria-labelledby','').split()
  if 'data-vertex' in d:self.markers+=1
  if 'data-centroid' in d:self.centroids+=1
  if 'data-valid-ring' in d:self.rings+=1
  if tag=='dt':self.dt+=1
  if tag=='dd':self.dd+=1
  if tag in ('script','iframe','object','embed'):self.active.append(tag)
docs=[]
for p,h in pins.items():
 raw=Path(p).read_bytes();assert hashlib.sha256(raw).hexdigest()==h;s=raw.decode();a=Scan();a.feed(s)
 assert set(a.refs)<=a.ids and a.dt==a.dd and not a.active
 assert 'minmax(min(100%,16rem),1fr)' in s and 'overflow-wrap:anywhere' in s and 'name="viewport"' in s
 assert (a.rings,a.centroids)==((1,1) if p=='valid.html' else (0,0));docs.append(dict(file=p,paired_terms=a.dt,markers=a.markers,rings=a.rings,centroids=a.centroids,valid_label_targets=len(a.refs)))
print(json.dumps(dict(pins=pins,pairs=results,docs=docs,negative_low_contrast=round(contrast('#aaaaaa','#ffffff'),6),actual_browser='NOT_RUN',screen_reader='NOT_RUN'),indent=2,sort_keys=True))
