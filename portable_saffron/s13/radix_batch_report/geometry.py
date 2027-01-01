"""Passive ordinal numeric representation status tiles."""
import hashlib,json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
PIN='a75e6abc55f5ac6e0c3d4f572d12e69b92353aa73aa5ac28e0a81ffe3a56c2ec'
STATE={'absent':('A','#475569'),'null':('N','#475569'),'blank':('B','#475569'),'invalid':('I','#374151'),'terminating':('T','#165e75'),'repeating':('R','#1e40af'),'truncated':('P','#5b416f')}
def svg(d):
 if hashlib.sha256(Path(__file__).with_name('radix_sparse.py').read_bytes()).hexdigest()!=PIN:raise ValueError('dependency mismatch')
 from radix_sparse import audit
 a=audit(d);rows=a['rows'];h=82+42*((len(rows)+7)//8);root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':f'0 0 640 {h}','role':'img','aria-label':f'Known {a["observed"]} of {a["declared"]} input values; ordinal status tiles'})
 ET.SubElement(root,'title').text=f'Known {a["observed"]} of {a["declared"]} input values'
 ET.SubElement(root,'rect',{'width':'640','height':str(h),'fill':'#ffffff'})
 ET.SubElement(root,'text',{'x':'16','y':'22','fill':'#15273c','font-size':'14'}).text=f'Known {a["observed"]} of {a["declared"]} input values'
 for i,r in enumerate(rows):
  state=r['expansion']['status']if r['state']=='observed'else r['state'];code,color=STATE[state];x=16+76*(i%8);y=36+42*(i//8)
  g=ET.SubElement(root,'g',{'data-index':str(i),'data-code':code})
  ET.SubElement(g,'title').text=f"{r['id']}: {state}"
  ET.SubElement(g,'rect',{'x':str(x),'y':str(y),'width':'68','height':'32','fill':color,'rx':'4'})
  ET.SubElement(g,'text',{'x':str(x+8),'y':str(y+21),'fill':'#ffffff','font-size':'13'}).text=f'{i+1} {code}'
 ET.SubElement(root,'text',{'x':'16','y':str(h-24),'fill':'#15273c','font-size':'12'}).text='T terminating; R repeating; P truncated prefix (observed)'
 ET.SubElement(root,'text',{'x':'16','y':str(h-8),'fill':'#15273c','font-size':'12'}).text='A absent; N null; B blank; I invalid (unobserved)'
 return ET.tostring(root,encoding='unicode')
if __name__=='__main__':
 try:
  from radix_round import unique,need
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(svg(json.loads(raw,object_pairs_hook=unique)))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
