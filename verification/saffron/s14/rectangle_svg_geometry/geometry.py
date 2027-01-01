"""Independent SVG coordinate checks, not browser rendering."""
import re,json,hashlib
from decimal import Decimal as D,localcontext
from xml.etree import ElementTree as ET
from pathlib import Path
PINS={'rect_report.py':'9d4f9cc8d44b5a715645ec9645a4d43247e91cc05cee7ae76adc5333fd09cc54','rect_csv.py':'2d11e4a6c7a294bb99eadfebe23ea580a5638bf3a56a9be51da14a3887b0a581','rect_sparse.py':'eb24e2238f12c1a8a90f75de4d2103f318b2e965b0ff46ea9b831faf419f4f7e','rectangle_coverage.py':'6677e76ccef3f1ea21b66d8e0161a3882619da8dc35e153b0390c5aeec9e8f73'}
N={'s':'http://www.w3.org/2000/svg'}
def parse(html):
 root=ET.fromstring(re.search(r'<svg\b.*?</svg>',html,re.S).group())
 return {g.get('data-rectangle'):tuple(D(g.find('s:rect',N).get(k))for k in ('x','y','width','height'))for g in root.findall('s:g',N)},root
def box(i,x,y,X,Y):return dict(id=i,x0=str(x),y0=str(y),x1=str(X),y1=str(Y))
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from rect_report import render
 q=lambda n:n.quantize(D('.001'))
 checks=0
 with localcontext() as ctx:
  ctx.prec=70
  for O in (0,10**18,-10**18):
   html=render({'rectangles':[box(f'r{i}',O+2*i,O+2*i,O+2*i+1,O+2*i+1)for i in range(32)]})
   got,root=parse(html)
   s=D(220)/63
   for i in range(32):
    a=q(16+2*i*s);b=q(16+(2*i+1)*s);c=q(36+(62-2*i)*s);d=q(36+(63-2*i)*s)
    assert got[f'r{i}']==(a,c,b-a,d-c);checks+=4
   assert len(got)==32
  h=render({'rectangles':[box('wide',0,0,19,1),box('top',0,1,19,2),{'id':'missing','x0':'0'}]})
  got,root=parse(h);assert got=={'wide':(D(16),D(68),D(608),D(32)),'top':(D(16),D(36),D(608),D(32))};checks+=8
  altered=h.replace('width="608.000"','width="607.000"',1);assert parse(altered)[0]!=got
  got,root=parse(render({'rectangles':[box('tiny',0,0,1,1),box('huge',0,0,10**9,10**9)]}));assert set(got)=={'huge'} and root.find('s:text[@data-omitted="1"]',N)is not None
 print(json.dumps(dict(coordinate_checks=checks,translated_cases=3,wide_case=True,alteration_detected=True,collapsed_not_drawn=True,scope='Static SVG attributes; browser and physical dimensions NOT_RUN'),sort_keys=True,indent=2))
if __name__=='__main__':main()
