"""Independent source SVG equal-scale coordinate and missing-ring test."""
import hashlib,json,itertools
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree as ET
assert hashlib.sha256(Path('polygon_report.py').read_bytes()).hexdigest()=='279513c630bc9e883df22932911b947904dc73f4c65f13004ec10cc19db0af34'
from polygon_report import plot
from polygon_coverage import audit
coordinates=0;valid_count=0;sparse_count=0;marker_count=0
def check(actual,expected):
 global coordinates
 v=F(actual);assert v<=expected<v+F(1,1000);coordinates+=1
for w,h in [(3,3),(100,1),(1,100),(10**13,1)]:
 for dx,dy in [(0,0),(10**18,-10**18)]:
  points=[(dx,dy),(dx+w,dy),(dx+w,dy+h),(dx,dy+h)]
  for mask in itertools.product((0,1),repeat=4):
   a=dict(points=[dict(x=str(x),y=str(y)) if yes else dict(x=str(x)) for (x,y),yes in zip(points,mask)])
   r=audit(a);root=ET.fromstring(plot(r));rings=root.findall('polygon');nodes=[c for c in root.findall('circle') if 'data-vertex' in c.attrib];centers=[c for c in root.findall('circle') if 'data-centroid' in c.attrib]
   assert len(rings)==int(all(mask)) and len(centers)==int(all(mask));assert len(nodes)==sum(mask);marker_count+=len(nodes)
   kept=[p for p,yes in zip(points,mask) if yes]
   if not kept:sparse_count+=1;continue
   xmin=min(x for x,y in kept);xmax=max(x for x,y in kept);ymin=min(y for x,y in kept);ymax=max(y for x,y in kept);wx=xmax-xmin;hy=ymax-ymin
   scale=min(([F(560,wx)] if wx else [])+([F(280,hy)] if hy else []) or [F(1)])
   def X(x):return F(320)-scale*wx/2+(x-xmin)*scale
   def Y(y):return F(180)-scale*hy/2+(ymax-y)*scale
   for c in nodes:
    i=int(c.get('data-vertex'));x,y=points[i];check(c.get('cx'),X(x));check(c.get('cy'),Y(y))
   if all(mask):
    valid_count+=1
    for token,(x,y) in zip(rings[0].get('points').split(),points):
     u,v=token.split(',');check(u,X(x));check(v,Y(y))
    check(centers[0].get('cx'),X(F(dx)+F(w,2)));check(centers[0].get('cy'),Y(F(dy)+F(h,2)))
   else:sparse_count+=1
bad=audit(dict(points=[dict(x='0',y='0'),dict(x='1',y='1'),dict(x='0',y='1'),dict(x='1',y='0')]))
root=ET.fromstring(plot(bad));assert not root.findall('polygon') and len(root.findall('circle'))==4
print(json.dumps(dict(mask_cases=valid_count+sparse_count,valid_rings=valid_count,missing_rings=sparse_count,markers=marker_count,exact_coordinate_intervals=coordinates,invalid_bowtie_no_ring=True,actual_browser='NOT_RUN'),indent=2,sort_keys=True))
