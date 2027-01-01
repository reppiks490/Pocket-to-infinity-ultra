"""Static count preview: first 64 ordered bins, ordinal x-axis."""
import json,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
PIN='556330266ff6ecad462b6618c4161fdd22e63c65bcdb17ee5a852b515d9e00b9'
def preview(data):
 if hashlib.sha256(Path(__file__).with_name('count_coverage.py').read_bytes()).hexdigest()!=PIN:raise ValueError('dependency mismatch')
 from count_coverage import audit
 a=audit(data);k=a['known'];bins=k['bins'][:64] if k else [];n=len(bins);total=len(k['bins']) if k else 0
 scope='Complete counts' if a['full'] is not None else 'Known subset only' if k else 'No valid count composition'
 root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':'0 0 640 220','role':'img','aria-label':scope+'; ordinal bin preview'})
 ET.SubElement(root,'title').text=scope
 ET.SubElement(root,'desc').text=f'First {n} of {total} bins in ascending order. Equal ordinal spacing, not numeric distance. Scaling uses maximum of displayed counts; positive bars at least one pixel. Exact values in titles and ledger.'
 ET.SubElement(root,'rect',{'x':'0','y':'0','width':'640','height':'220','fill':'#ffffff'})
 ET.SubElement(root,'text',{'x':'16','y':'22','fill':'#15273c','font-size':'14'}).text=f'{scope}: first {n} of {total} bins'
 if n:
  peak=max(int(b['count']) for b in bins)
  for i,b in enumerate(bins):
   c=int(b['count']);h=max(1,160*c//peak);x=16+608*i//n;end=16+608*(i+1)//n
   r=ET.SubElement(root,'rect',{'x':str(x),'y':str(190-h),'width':str(end-x-2),'height':str(h),'fill':'#165e75','data-ordinal':str(i)})
   ET.SubElement(r,'title').text=f"Bin {b['value']}: {b['count']} (exact share {b['fraction']})"
 ET.SubElement(root,'text',{'x':'16','y':'211','fill':'#15273c','font-size':'12'}).text='Ordinal preview; exact counts in ledger.'
 return ET.tostring(root,encoding='unicode')
