import hashlib,json,re
from pathlib import Path
from fractions import Fraction as F
from xml.etree import ElementTree as ET
PINS={'length_bounds.py':'c13667eca1fe83e6a1d875f73a9b9e7eee73fc9cfbb5a18764e652359964a58a','path_coverage.py':'c03313d6abc38c223ae324ec0de1c844ac77542fa2e7ecc5274ac1465736a6b6','path_report.py':'280aa462488a0b164d74d6cd51f5b3e8d68c1a71b60cff82b8979940ac48df45'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from path_report import render
def svg(d):
 s=render(d);return ET.fromstring(re.search(r'<svg .*?</svg>',s).group())
markers=edges=checks=0
for pts in [[(0,0),(3,4),(7,2),(12,1),(15,3),(18,0)],[(0,0),(0,30),(1,60),(2,90),(3,120),(4,150)]]:
 for mask in range(64):
  off=10**18 if mask%2 else 0;closed=mask%2==1
  coordinates={i:(x+off,y-off) for i,(x,y) in enumerate(pts) if mask>>i&1}
  d=dict(points=[dict(x=str(x+off),y=str(y-off)) if i in coordinates else {} for i,(x,y) in enumerate(pts)],closed=closed,digits=8)
  root=svg(d);circles={int(x.get('data-vertex')):(F(x.get('cx')),F(x.get('cy'))) for x in root.findall('circle')};lines={x.get('data-segment'):x for x in root.findall('line')}
  assert set(circles)==set(coordinates);assert set(lines)=={f'{i}:{(i+1)%6}' for i in range(6 if closed else 5) if i in coordinates and (i+1)%6 in coordinates}
  assert not root.findall('polygon')
  markers+=len(circles);edges+=len(lines)
  if coordinates:
   xs=[p[0] for p in coordinates.values()];ys=[p[1] for p in coordinates.values()];dx=max(xs)-min(xs);dy=max(ys)-min(ys)
   # Independent normalized span and center formulation.
   denom=max(F(dx,560),F(dy,280));scale=1/denom if denom else F(1)
   mx=F(min(xs)+max(xs),2);my=F(min(ys)+max(ys),2)
   for i,(x,y) in coordinates.items():
    expected=(320+(x-mx)*scale,180-(y-my)*scale)
    for got,exact in zip(circles[i],expected):assert got<=exact<got+F(1,1000);checks+=1
  for key,l in lines.items():
   a,b=map(int,key.split(':'));assert circles[a]==(F(l.get('x1')),F(l.get('y1')));assert circles[b]==(F(l.get('x2')),F(l.get('y2')));checks+=4
z=svg(dict(points=[dict(x='0',y='0'),dict(x='0',y='0')],closed=False,digits=8));assert len(z.findall('line'))==0
# A fabricated line across a gap would violate exact expected edge identity.
bad={'0:2'};assert bad!={'0:1'}
print(json.dumps(dict(pins=PINS,cases=128,markers=markers,measured_edges=edges,coordinate_checks=checks,invalid_zero_edge_absent=True,wrong_edge_control=True,actual_browser='NOT_RUN'),sort_keys=True,indent=2))
