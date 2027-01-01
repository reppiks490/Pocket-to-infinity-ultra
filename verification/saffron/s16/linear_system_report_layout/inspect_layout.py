import hashlib,json
from pathlib import Path
from html.parser import HTMLParser
PINS={'example.html':'bb4459f7cf3ccffee356f761feb3cc9eedcc1dc2d6ea79ed4ee346e7dc7b2ee4','contradiction.html':'05cf4d97b6e36a9c08656b158b0dd8877d7ea593689ef3c86fd65b88715e9fd1','system_report.py':'92207ca7fc75a1bb0aed870c998615b7fbd68b69356276fcdc1414a751f9809c'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
def lum(c):
 rgb=[int(c[i:i+2],16)/255 for i in (1,3,5)]
 return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),rgb))
def contrast(a,b):
 x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
pairs=[('body','#17263a','#eaf0f5',4.5),('header','#ffffff','#17263a',4.5),('card','#17263a','#ffffff',4.5),('label','#34455b','#ffffff',4.5),('heading','#126654','#ffffff',4.5),('observed code','#ffffff','#126654',4.5),('zero code','#ffffff','#34455b',4.5),('absent code','#17263a','#eaf0f5',4.5),('null code','#ffffff','#8a3218',4.5),('blank code','#17263a','#f4f7fa',4.5),('invalid code','#ffffff','#8a3218',4.5),('border vs absent','#65778b','#eaf0f5',3),('border vs blank','#65778b','#f4f7fa',3),('border vs panel','#65778b','#ffffff',3)]
result=[]
for role,a,b,t in pairs:
 r=contrast(a,b);assert r>=t,(role,r);result.append(dict(role=role,ratio=round(r,6),threshold=t))
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.refs=[];self.dt=self.dd=self.cells=0;self.active=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if 'id'in d:assert d['id'] not in self.ids;self.ids.add(d['id'])
  self.refs+=d.get('aria-labelledby','').split()
  if tag=='dt':self.dt+=1
  if tag=='dd':self.dd+=1
  if 'data-cell'in d:self.cells+=1
  if tag in ('script','iframe','object','embed') or any(k.startswith('on') for k in d):self.active.append(tag)
docs=[]
for p in ('example.html','contradiction.html'):
 s=Path(p).read_text();a=Scan();a.feed(s);assert set(a.refs)<=a.ids and a.dt==a.dd and not a.active
 assert 'minmax(min(100%,16rem),1fr)' in s and 'overflow-wrap:anywhere' in s and 'height:auto' in s and 'name="viewport"' in s
 assert 'V: observed nonzero; 0: observed zero; A: absent; N: null; B: blank; I: invalid' in s
 assert a.cells==(9 if p=='example.html' else 6)
 docs.append(dict(file=p,cells=a.cells,paired_terms=a.dt,aria_references=len(a.refs),no_active=True))
negative=contrast('#aaaaaa','#ffffff');assert negative<4.5
print(json.dumps(dict(pins=PINS,pairs=result,docs=docs,min_text=min(x['ratio'] for x in result if x['threshold']==4.5),min_border=min(x['ratio'] for x in result if x['threshold']==3),negative=round(negative,6),actual_browser='NOT_RUN',scope='Static source contrast and semantic labels only, no accessibility certification.'),sort_keys=True,indent=2))
