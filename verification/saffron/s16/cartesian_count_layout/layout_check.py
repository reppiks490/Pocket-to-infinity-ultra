"""Static contrast/markup verification only; no actual rendering."""
import re,json,hashlib
from pathlib import Path
from html.parser import HTMLParser
PINS={'count_report.py':'6e73e46623150581029f3bcdb92f57f5e32ea4f5888973f4fb536d9a13abeb81','geometry.py':'09a5dad7fcac3af95606dd56807db7956230084fecb4d26d2663afc3182bd5e8','example.html':'74d1d15ee7111bc1505df0b5ff19e1588ed3ddd82360c0352391a53b9ddfb09d','complete.html':'16bf48cc91c11020d30b153b79e3ab25d17e01a593c9faae59ce41d8d674ecd4'}
def lumen(s):
 v=[int(s[i:i+2],16)/255 for i in (1,3,5)]
 return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x,w in zip(v,(.2126,.7152,.0722)))
def contrast(a,b):
 x,y=sorted((lumen(a),lumen(b)));return (y+.05)/(x+.05)
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.tags=[]
 def handle_starttag(self,t,a):self.tags.append((t,dict(a)))
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 pairs=[('body text','#15273c','#f1f5f9',4.5),('section text','#15273c','#ffffff',4.5),('table headings','#ffffff','#165e75',4.5),('graphic bars','#165e75','#ffffff',3),('table boundary','#64748b','#ffffff',3),('focus outline','#165e75','#ffffff',3),('outer boundary','#64748b','#f1f5f9',3)]
 res=[]
 for label,a,b,t in pairs:
  v=contrast(a,b);assert v>=t;res.append(dict(label=label,ratio=round(v,6),minimum=t))
 assert contrast('#dddddd','#ffffff')<3
 for f in ('example.html','complete.html'):
  h=Path(f).read_text();p=Scan();p.feed(h);tags=p.tags
  assert len([1 for t,a in tags if t=='h1'])==1
  assert len([1 for t,a in tags if t=='th' and a.get('scope')=='col'])==14
  assert any(t=='meta' and a.get('name')=='viewport' for t,a in tags)
  assert any(t=='div' and a.get('role')=='region' and a.get('tabindex')=='0' and a.get('aria-labelledby')=='ledger' for t,a in tags)
  assert any(t=='svg' and a.get('role')=='img' and a.get('aria-label') for t,a in tags)
  assert not any(t in ('script','iframe','link','img') for t,a in tags)
  assert all(not any(k.startswith('on') for k in a) for t,a in tags)
  assert 'overflow:auto' in h and 'svg{width:100%;height:auto' in h and 'outline:3px solid #165e75' in h
  assert 'animation:' not in h and 'transition:' not in h
 print(json.dumps(dict(contrast=res,files=2,light_control_refused=True,scope='Static source only; no actual viewport, assistive technology, rendering, or keyboard testing',browser='NOT_RUN'),sort_keys=True,indent=2))
if __name__=='__main__':main()
