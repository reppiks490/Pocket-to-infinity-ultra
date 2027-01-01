import json,hashlib
from fractions import Fraction
from xml.etree import ElementTree as ET
from geometry import preview
def main():
 checks=0
 for n in (1,2,3,4,5,8,16,31,32):
  for m in (1,2,3,4,8,16,31,32):
   d={'left':[{'value':str(i*10000000000000000),'count':str(i+1)} for i in range(n)],'right':[{'value':str(j),'count':str(j+1)} for j in range(m)]}
   raw=preview(d);root=ET.fromstring(raw);rs=[x for x in root if 'data-ordinal'in x.attrib];exact=[(i*10000000000000000+j,(i+1)*(j+1)) for i in range(n) for j in range(m)][:64];assert len(rs)==len(exact)
   peak=max(v for _,v in exact)
   for i,(r,(key,c)) in enumerate(zip(rs,exact)):
    x,y,w,h=[int(r.attrib[z]) for z in ('x','y','width','height')];assert h==max(1,int(Fraction(c,peak)*160));assert 16<=x<x+w<=624 and y+h==190
    assert r[0].text.startswith(f'Bin {key}: {c} ');checks+=1
   assert all(int(a.attrib['x'])+int(a.attrib['width'])<int(b.attrib['x']) for a,b in zip(rs,rs[1:]))
   assert f'first {len(exact)} of {n*m} bins' in raw
 d={'left':[{'value':'1','count':None},{'value':'2','count':'1'}],'right':[{'value':'0','count':'1'}]};assert 'Known subset only' in preview(d)
 altered=preview(d).replace('height="160"','height="161"')
 r=next(x for x in ET.fromstring(altered) if 'data-ordinal' in x.attrib)
 try:assert int(r.attrib['y'])+int(r.attrib['height'])==190
 except AssertionError:pass
 else:raise AssertionError('negative control failed')
 print(json.dumps(dict(cases=72,bars_checked=checks,max_preview=64,scope='Static SVG geometry only; no browser or image rendering',subset_label=True,altered_height_detected=True),sort_keys=True,indent=2))
if __name__=='__main__':main()
