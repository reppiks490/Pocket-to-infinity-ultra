"""Static five-class pair-order SVG for explicitly known subset."""
import json,csv,io,sys,hashlib
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree as ET
PIN='f8fcf826c39e3d7cbd264b61b7668a37120f7de4f4bfd7734a0df4e4efba6051'
K='concordant discordant left_tie right_tie both_tie'.split()
def svg(d):
 if hashlib.sha256(Path(__file__).with_name('rank_csv.py').read_bytes()).hexdigest()!=PIN:raise ValueError('dependency mismatch')
 from rank_csv import export
 rows=list(csv.DictReader(io.StringIO(export(d),newline='')));cover={r['metric']:r['value']for r in rows if r['kind']=='coverage'};c=next((r for r in rows if r['kind']=='counts'),None);n=int(cover['known_pairs']);declared=int(cover['declared_pairs'])
 root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':'0 0 640 240','role':'img','aria-label':f'Known {n} of {declared} declared pairs; five exact class counts'})
 ET.SubElement(root,'title').text=f'Known {n} / {declared} declared pairs'
 ET.SubElement(root,'rect',{'width':'640','height':'240','fill':'#ffffff'})
 ET.SubElement(root,'text',{'x':'16','y':'22','fill':'#15273c','font-size':'14'}).text=f'Known {n} of {declared} declared pairs; '+(c['scope']if c else 'unavailable')
 for i,k in enumerate(K):
  y=40+i*37;v=int(c[k])if c else None;g=ET.SubElement(root,'g',{'data-class':k,'data-count':str(v)if v is not None else 'unknown'})
  ET.SubElement(g,'text',{'x':'16','y':str(y+17),'fill':'#15273c','font-size':'13'}).text=k.replace('_',' ')
  ET.SubElement(g,'rect',{'x':'160','y':str(y),'width':'300','height':'24','fill':'#ffffff','stroke':'#64748b'})
  if v:
   w=round(F(v,n)*300000);ET.SubElement(g,'rect',{'x':'160','y':str(y),'width':f'{w//1000}.{w%1000:03d}','height':'24','fill':'#165e75'})
  ET.SubElement(g,'text',{'x':'476','y':str(y+17),'fill':'#15273c','font-size':'13'}).text=f'{v}/{n}'if v is not None else 'unknown'
 return ET.tostring(root,encoding='unicode')
if __name__=='__main__':
 try:
  from rank_compare import unique,need
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(svg(json.loads(raw,object_pairs_hook=unique)))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
