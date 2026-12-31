import json,sys,hashlib,xml.etree.ElementTree as E
from fractions import Fraction as F
from pathlib import Path
# Exact declared-color analysis only, no rendering.
raw=Path('boxplot.svg').read_bytes()
root=E.fromstring(raw);ns={'s':'http://www.w3.org/2000/svg'}
bg=root.find('s:rect',ns).attrib['fill']
box=root.findall('s:rect',ns)[1];fg=box.attrib['fill'];opacity=F(box.attrib['fill-opacity'])
def rgb(h):return [int(h[i:i+2],16) for i in (1,3,5)]
def lum(v):
 c=[float(F(x,255)) for x in v];vals=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c];return sum(k*x for k,x in zip([.2126,.7152,.0722],vals))
def ratio(a,b):
 x,y=sorted((lum(a),lum(b)));return (y+.05)/(x+.05)
bgv=rgb(bg);f=rgb(fg);blend=[opacity*x+(1-opacity)*y for x,y in zip(f,bgv)]
assert root.attrib['viewBox']=='0 0 960 600' and all(x.attrib['fill-opacity']=='0.32' for x in root.findall('s:rect',ns)[1:])
median=rgb('#eef2ff');cases=[]
for id,a,b,expected in [('translucent-fill-vs-bg',blend,bgv,False),('opaque-outline-vs-bg',f,bgv,True),('median-vs-composited-fill',median,blend,True),('outline-vs-composited-fill',f,blend,True)]:
 value=ratio(a,b);actual=value>=3
 cases.append(dict(id=id,contrast=value,criterion='3:1 illustrative non-text adjacency',expected=expected,actual=actual,pass_=expected==actual))
for viewport in [320,375,768]:
 # At width-fit, viewBox scaling maps authored SVG units to CSS pixels.
 sizes={str(k):str(F(k*viewport,960)) for k in [10,11,23]}
 expected={320:{'10':'10/3','11':'11/3','23':'23/3'},375:{'10':'125/32','11':'275/64','23':'575/64'},768:{'10':'8','11':'44/5','23':'92/5'}}[viewport]
 cases.append(dict(id=f'conditional-fit-{viewport}',expected=expected,actual=sizes,pass_=expected==sizes))
assert ratio(f,bgv)>=3 and ratio(blend,bgv)<3 # opacity-on/off distinction, not a chart failure; opaque outline exists
print(json.dumps(dict(target_commit='4aa3f1ef1ea696d11c7f8616511884bc26c152b8',artifact_sha256=hashlib.sha256(raw).hexdigest(),python=sys.version,scope='static declared sRGB compositing and conditional width-fit; no measured browser, rendering or WCAG certification; outline and median contrast not whole-chart accessibility',colors={'background':bg,'outline':fg,'opacity':str(opacity),'composite':[str(x) for x in blend]},cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
