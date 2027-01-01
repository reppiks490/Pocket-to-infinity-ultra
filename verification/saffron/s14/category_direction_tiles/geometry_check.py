"""Independent static category direction tile geometry."""
import hashlib,json,csv,io
from pathlib import Path
from xml.etree import ElementTree as ET
PINS={'histogram_report.py':'8cac38525ddcfcf0a6ce0aafe620a5ffd10cc0239636a7356e68ac596799b55e','histogram_csv.py':'4f55966f054f9f78d4ca6940fdbc6521529f5f4efc59284788e189d8dbfa26b9'}
def check(raw,k,codes):
 root=ET.fromstring(raw);n=min(len(k),64);w,h=map(int,root.attrib['viewBox'].split()[2:]);assert w==640 and h==48+42*((n+7)//8)
 gs=[g for g in root if 'data-category'in g.attrib];assert len(gs)==n and f'first {n} of {len(k)} categories' in root[0].text
 for i,g in enumerate(gs):
  assert g.attrib=={'data-category':str(i),'data-code':codes[i]};r,t=g[1],g[2];x,y,ww,hh=[int(r.attrib[z])for z in ('x','y','width','height')]
  assert (x,y,ww,hh)==(16+76*(i%8),32+42*(i//8),68,34) and x+ww<=w and y+hh<=h
  assert t.text==f'{i+1} {codes[i]}' and g[0].text.startswith(k[i]+':')
 return len(gs)
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from histogram_report import preview
 from histogram_csv import export
 def svg(d):return preview(list(csv.reader(io.StringIO(export(d),newline=''))))
 total=0
 for n in range(1,129):
  k=[f'c{i}'for i in range(n)];d={'categories':k,'left':{x:'1'for x in k},'right':{x:'2'for x in k}};total+=check(svg(d),k,['=']*n)
 k=['a','b','c','d'];d={'categories':k,'left':{'a':'2','b':'1','c':'0'},'right':{'a':'1','b':'1','c':'1'}};raw=svg(d);total+=check(raw,k,['-','=','+','?']);assert 'unknown_incomplete' in raw
 try:check(raw.replace('width="68"','width="80"',1),k,['-','=','+','?'])
 except AssertionError:pass
 else:raise AssertionError('altered width not detected')
 print(json.dumps(dict(cases=129,tiles=total,first64_cap=True,altered_detected=True,scope='static SVG XML only, no rendering or physical scale'),sort_keys=True,indent=2))
if __name__=='__main__':main()
