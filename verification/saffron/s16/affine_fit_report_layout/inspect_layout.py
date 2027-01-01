import hashlib,json
from pathlib import Path
from html.parser import HTMLParser
PINS={'example.html':'30031651c10c6473a343961946a50876dbd093f370e586686d9872ab1268a36a','complete.html':'62708f659a035066788ffc334c72ab1056c1a21469cbb0e4b33df57cf5d0a063'}
def lum(c):
 rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
 return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),rgb))
def contrast(a,b):
 x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
pairs=[('body','#17263a','#eaf0f5',4.5),('header','#ffffff','#17263a',4.5),('card','#17263a','#ffffff',4.5),('label','#34455b','#ffffff',4.5),('heading','#126654','#ffffff',4.5),('empty plot text','#34455b','#f4f7fa',4.5),('line vs plot','#126654','#f4f7fa',3),('vertex vs plot','#17263a','#f4f7fa',3),('line vs separator','#126654','#ffffff',3),('check square vs plot','#8a3218','#f4f7fa',3),('check square vs separator','#8a3218','#ffffff',3)]
result=[]
for role,a,b,t in pairs:
 c=contrast(a,b);assert c>=t;result.append(dict(role=role,ratio=round(c,6),threshold=t))
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.refs=[];self.dt=self.dd=self.edges=self.vertices=0;self.active=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if 'id'in d:assert d['id'] not in self.ids;self.ids.add(d['id'])
  self.refs+=d.get('aria-labelledby','').split()
  if tag=='dt':self.dt+=1
  if tag=='dd':self.dd+=1
  if 'data-observation'in d:self.vertices+=1
  if 'data-fit-line'in d:self.edges+=1
  if tag in ('script','iframe','object','embed') or any(k.startswith('on') for k in d):self.active.append(tag)
docs=[]
for p,h in PINS.items():
 b=Path(p).read_bytes();assert hashlib.sha256(b).hexdigest()==h;s=b.decode();a=Scan();a.feed(s)
 assert set(a.refs)<=a.ids and a.dt==a.dd and not a.active
 assert 'minmax(min(100%,16rem),1fr)' in s and 'overflow-wrap:anywhere' in s and 'name="viewport"' in s and 'height:auto' in s
 assert 'Circles: fit rows' in s and 'Squares: check rows' in s and 'Line restricted to observed fit x domain' in s and 'Outside fit range' in s
 assert a.edges==1 and a.vertices==(3 if p=='example.html' else 4)
 docs.append(dict(file=p,edges=a.edges,vertices=a.vertices,paired_terms=a.dt,aria_references=len(a.refs),no_active=True))
negative=contrast('#aaaaaa','#ffffff');assert negative<4.5
print(json.dumps(dict(pins=PINS,pairs=result,docs=docs,min_text=min(x['ratio'] for x in result if x['threshold']==4.5),min_geometry=min(x['ratio'] for x in result if x['threshold']==3),negative=round(negative,6),actual_browser='NOT_RUN',scope='Static source colors and semantics; not accessibility certification.'),sort_keys=True,indent=2))
