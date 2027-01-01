"""Static contrast/markup verification only; no actual rendering."""
import re,json,hashlib
from pathlib import Path
from html.parser import HTMLParser
PINS={'matrix_report.py':'070b7dd2b6aec318173313c4f1082e556d45d43e82578fa3f24ec16dda4b7c47','example.html':'49ed195f89df30f6eb9b52f55d89161444d4c02bd638f3d45ffd6bd671eec33e','complete.html':'5117f997c9be4266b485c603c401708daa3fb28f2118832fb614a1bf863e2a98'}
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
 pairs=[('body text','#15273c','#f1f5f9',4.5),('section text','#15273c','#ffffff',4.5),('table headings','#ffffff','#165e75',4.5),('down tile','#ffffff','#165e75',4.5),('up tile','#ffffff','#1e40af',4.5),('missing/unrounded tile','#ffffff','#475569',4.5),('unchanged tile','#ffffff','#374151',4.5),('table boundary','#64748b','#ffffff',3),('focus outline','#165e75','#ffffff',3),('outer boundary','#64748b','#f1f5f9',3)]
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
  assert '+ = up; - = down; = = unchanged; ? = missing or invalid; R = observed but not rounded' in h
  assert 'ordinal cell position' in h
 print(json.dumps(dict(contrast=res,files=2,light_control_refused=True,scope='Static source only; no actual viewport, assistive technology, rendering, or keyboard testing',browser='NOT_RUN'),sort_keys=True,indent=2))
if __name__=='__main__':main()
