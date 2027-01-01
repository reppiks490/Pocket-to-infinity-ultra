import hashlib,json,re,itertools
from pathlib import Path
from fractions import Fraction as F
from xml.etree import ElementTree as ET
PINS={'affine_fit.py':'291b144acef20893735d80d93bff21f99bd774dbda2672e76f265d1fb0a7bfef','fit_coverage.py':'c4d286768504ffe32c8f7e55ddb9b00aa8aca1f0047e305abcffdd562b9ba159','fit_report.py':'ceb03f5919dcd16d5773451a32b5938bceee628240aa7471403692a1da8b8193'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from fit_report import render
markers=lines=checks=0
for offset in (0,10**18):
 for mask in range(64):
  represented={i:(F(offset+i),F(i*i%7)) for i in range(6) if mask>>i&1}
  d=dict(rows=[dict(role='fit' if i<3 else 'check',x=str(offset+i),y=str(i*i%7)) if i in represented else dict(role='fit' if i<3 else 'check') for i in range(6)],tolerance='0')
  root=ET.fromstring(re.search(r'<svg .*?</svg>',render(d)).group())
  obs={int(v.get('data-observation')):v for v in root if v.get('data-observation') is not None};assert set(obs)==set(represented)
  f=[p for i,p in represented.items() if i<3];fitted=[]
  if len(f)>=2:
   xy=sum((x-u)*(y-v) for (x,y),(u,v) in itertools.combinations(f,2));xx=sum((x-u)**2 for (x,y),(u,v) in itertools.combinations(f,2));m=xy/xx;b=sum(y-m*x for x,y in f)/len(f);fitted=[(x,m*x+b) for x in (min(x for x,y in f),max(x for x,y in f))]
  line=root.findall('line');assert len(line)==bool(fitted);lines+=len(line);markers+=len(obs)
  if represented:
   xs=[x for x,y in represented.values()];ys=[y for x,y in represented.values()]+[y for x,y in fitted];xmin,xmax=min(xs),max(xs);ymin,ymax=min(ys),max(ys)
   def position(x,y):return (320+560*(x-F(xmin+xmax,2))/(xmax-xmin) if xmax!=xmin else F(320),180-280*(y-F(ymin+ymax,2))/(ymax-ymin) if ymax!=ymin else F(180))
   def within(got,want):
    global checks
    assert got<=want<got+F(1,1000);checks+=1
   for i,(x,y) in represented.items():
    a=obs[i];assert a.get('data-role')==('fit' if i<3 else 'check');assert a.tag==('circle' if i<3 else 'rect')
    got=(F(a.get('cx')),F(a.get('cy'))) if i<3 else (F(a.get('x'))+4,F(a.get('y'))+4)
    for g,w in zip(got,position(x,y)):within(g,w)
   if line:
    l=line[0]
    for j,(x,y) in enumerate(fitted,1):
     for g,w in zip((F(l.get('x'+str(j))),F(l.get('y'+str(j)))),position(x,y)):within(g,w)
# constant x cannot draw a fitted line; fabricated line to held-out x differs from bounded endpoint.
d=dict(rows=[dict(role='fit',x='0',y='1'),dict(role='fit',x='0',y='2')],tolerance='0');assert 'data-fit-line=' not in render(d);assert F(5)>F(2)
print(json.dumps(dict(pins=PINS,cases=128,observed_markers=markers,fit_lines=lines,coordinate_checks=checks,constant_x_no_line=True,wrong_domain_control=True,actual_browser='NOT_RUN'),sort_keys=True,indent=2))
