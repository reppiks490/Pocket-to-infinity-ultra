"""Independent static ordinal query tile geometry, no render claim."""
from pathlib import Path
import hashlib,csv,io,json
from xml.etree import ElementTree as ET
PINS={'poly_report.py':'cc88e59ba10823ba1b133b913ffea4f49a9ed31dbce3b91db3637a8d55d11428','poly_csv.py':'bfa1a41b2820c7fa3d83e8364ce2bdd9e702ba9d8e7b72ad2d10fd50324363f5'}
def check(raw,n,expected):
 root=ET.fromstring(raw);w,h=map(int,root.attrib['viewBox'].split()[2:]);assert w==640 and h==48+42*((n+7)//8)
 gs=[g for g in root if 'data-query' in g.attrib];assert len(gs)==n
 for i,g in enumerate(gs):
  status,code=expected[i];assert g.attrib=={'data-query':str(i),'data-status':status}
  r,t=g[1],g[2];x,y,ww,hh=[int(r.attrib[k])for k in ('x','y','width','height')]
  assert (x,y,ww,hh)==(16+76*(i%8),32+42*(i//8),68,34)
  assert x+ww<=w and y+hh<=h and t.text==f'{i+1} {code}'
  assert g[0].text.startswith(f'Query {i+1}: ') and status in g[0].text
 return len(gs)
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from poly_report import preview
 from poly_csv import export
 def svg(d):return preview(list(csv.reader(io.StringIO(export(d),newline=''))))
 points=[dict(x='-1',y='-1'),dict(x='1',y='1')];vals=['-1','0','2'];codes=[('node','N'),('interpolated','I'),('outside_declared_nodes','O')]
 total=0
 for n in range(65):
  q=[vals[i%3]for i in range(n)];r=svg(dict(points=points,queries=q));total+=check(r,n,[codes[i%3]for i in range(n)])
 u=svg(dict(points=[{},{}],queries=['0']*64));total+=check(u,64,[('unavailable','?')]*64)
 s=svg(dict(points=points+[{'x':'3'}],queries=['-1','0','2']));assert 'known_subset' in s;total+=check(s,3,codes)
 try:check(s.replace('width="68"','width="80"',1),3,codes)
 except AssertionError:pass
 else:raise AssertionError('negative control failed')
 print(json.dumps(dict(cases=67,tiles=total,zero_and_max=True,altered_detected=True,scope='static SVG XML; no actual browser, rendering or physical scale'),sort_keys=True,indent=2))
if __name__=='__main__':main()
