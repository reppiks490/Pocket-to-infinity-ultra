"""Independent SVG source geometry from exact mask, no rendered pixel proof."""
from pathlib import Path
from fractions import Fraction as F
from xml.etree import ElementTree as ET
import itertools,json,hashlib
assert hashlib.sha256(Path('curve_report.py').read_bytes()).hexdigest()=='be8d5a016f4316a603e09185028696903ad209ef94f30515f24450b3ae6164d9'
from curve_report import plot
from curve_gap import audit
xs=[0,1,3,6,10,15,21];ys=[2*x-10 for x in xs]
line_count=gap_count=point_count=coords=0
def close(v,target):
 global coords
 assert F(v)<=target<F(v)+F(1,1000),(v,target)
 coords+=1
for mask in itertools.product((False,True),repeat=7):
 r=audit(dict(points=[dict(x=str(x),y=str(y) if ok else None) for x,y,ok in zip(xs,ys,mask)],queries=[]))
 root=ET.fromstring(plot(r));lines=root.findall('line');gaps=[q for q in root.findall('rect') if 'data-gap' in q.attrib];nodes=root.findall('circle')
 valid=[i for i in range(6) if mask[i] and mask[i+1]]
 assert [int(q.get('data-covered')) for q in lines]==valid and [int(q.get('data-gap')) for q in gaps]==[i for i in range(6) if i not in valid]
 assert [int(q.get('data-node')) for q in nodes]==[i for i,v in enumerate(mask) if v]
 known=[y for y,ok in zip(ys,mask) if ok]
 def x(i):return 40+560*F(xs[i],21)
 def y(i):return F(285,2) if max(known)==min(known) else 250-215*F(ys[i]-min(known),max(known)-min(known))
 for l in lines:
  i=int(l.get('data-covered'));close(l.get('x1'),x(i));close(l.get('x2'),x(i+1));close(l.get('y1'),y(i));close(l.get('y2'),y(i+1))
 for g in gaps:
  i=int(g.get('data-gap'));close(g.get('x'),x(i));close(g.get('width'),x(i+1)-x(i))
 for node in nodes:
  i=int(node.get('data-node'));close(node.get('cx'),x(i));close(node.get('cy'),y(i))
 line_count+=len(lines);gap_count+=len(gaps);point_count+=len(nodes)
a=dict(points=[dict(x='0',y='0'),dict(x='0.000000000000000001',y=None),dict(x='100000000000000000000000',y='1')],queries=[])
r=ET.fromstring(plot(audit(a)));assert not r.findall('line')
assert r.findall('rect')[1].get('width')=='0.000' # known visual quantization, exact text retains interval
assert line_count==192 and gap_count==576 and point_count==448
print(json.dumps(dict(mask_cases=128,covered_lines=line_count,gap_rectangles=gap_count,observed_nodes=point_count,exact_coordinate_intervals=coords,extreme_collapsed_gap_detected=True,scope='source SVG only',actual_browser='NOT_RUN'),indent=2,sort_keys=True))
