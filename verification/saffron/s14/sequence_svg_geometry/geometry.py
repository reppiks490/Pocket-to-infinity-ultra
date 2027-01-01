"""Independent static signed ordinal geometry and qualitative marker controls."""
import re,json,hashlib
from pathlib import Path
from decimal import Decimal as D,localcontext
from xml.etree import ElementTree as ET
PINS={'sequence_product.py':'ade677864a888e4278fc1dfa3580204a352fa977a305b1a6a468924a8eb68a28','sequence_sparse.py':'93d1b2512e650cdfe91f7f5c1c16d09a84f64df8399c55bfb52d726c250d1159','sequence_csv.py':'ec3aacabd43524e10429c05700e8b1671aa1622d20bc7fb151d3847693203dd6','sequence_report.py':'7d460266b90516b2b29d6932a14b0976c0f239122623538e8f3b35e37a76d872'}
NS={'s':'http://www.w3.org/2000/svg'}
def parse(h):
 r=ET.fromstring(re.search(r'<svg\b.*?</svg>',h,re.S).group());return r,r.findall('s:g',NS)
def attrs(g):
 r=g.find('s:rect',NS);return tuple(D(r.get(k))for k in ('x','y','width','height'))
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from sequence_report import render
 checks=0
 with localcontext() as c:
  c.prec=70
  for val in ('1','-1'):
   d=dict(left_count=32,right_count=32,left={str(i):'1'for i in range(32)},right={str(i):val for i in range(32)});h=render(d);r,g=parse(h);assert len(g)==63
   for i,z in enumerate(g):
    n=min(i+1,63-i);height=(D(110)*n/32).quantize(D('.001'));x=20+round(D(600)*i/63)
    assert z.get('data-index')==str(i) and z.get('data-kind')=='complete';assert attrs(z)==(D(x),145-height if val=='1'else D(145),D(7),height);checks+=4
   altered=h.replace('height="110.000"','height="109.000"',1);assert attrs(parse(altered)[1][31])!=attrs(g[31])
  d=dict(left_count=2,right_count=1,left={'0':'1','1':'-2'},right={'0':'1'});r,g=parse(render(d));assert attrs(g[0])==(D(20),D(90),D(24),D(55));assert attrs(g[1])==(D(320),D(145),D(24),D(110));checks+=8
  d=dict(left_count=2,right_count=2,left={'0':'0'},right={'0':'1','1':'1'});r,g=parse(render(d));assert [z.findtext('s:text',namespaces=NS)for z in g]==['0','0*','?']
  d=dict(left_count=3,right_count=1,left={'0':'1','1':'1000000000000000000','2':'-1'},right={'0':'1'});r,g=parse(render(d));assert [g[i].findtext('s:text',namespaces=NS)for i in (0,2)]==['~','~'];assert r.find('s:text[@data-omitted="2"]',NS)is not None
 print(json.dumps(dict(coordinate_checks=checks,maximum_signed_cases=2,altered_height_detected=True,zero_partial_unknown_distinct=True,collapsed_values_disclosed=2,scope='Static SVG attributes only, actual browser and rendering NOT_RUN'),sort_keys=True,indent=2))
if __name__=='__main__':main()
