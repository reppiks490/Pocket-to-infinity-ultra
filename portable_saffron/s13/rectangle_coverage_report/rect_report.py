"""Static exact count ledger, no script, external assets or prediction."""
import csv,io,json,sys,hashlib,html
from pathlib import Path
PINS={'rect_csv.py':'2d11e4a6c7a294bb99eadfebe23ea580a5638bf3a56a9be51da14a3887b0a581'}
def preview(rows):
 from fractions import Fraction as F
 from xml.etree import ElementTree as ET
 data=[dict(zip(rows[0],r))for r in rows[1:]]
 coords={(r['id'],r['coordinate']):F(r['exact']) for r in data if r['kind']=='coordinate' and r['status']=='valid'}
 ids=[r['id']for r in data if r['kind']=='rectangle']
 root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':'0 0 640 280','role':'img','aria-label':'Approximate equal-aspect preview of known valid abstract rectangles'})
 ET.SubElement(root,'title').text='Known valid rectangles only'
 ET.SubElement(root,'rect',{'width':'640','height':'280','fill':'#ffffff'})
 ET.SubElement(root,'text',{'x':'16','y':'22','fill':'#15273c','font-size':'14'}).text='Known valid geometry; exact values below'
 if not ids:
  ET.SubElement(root,'text',{'x':'16','y':'60','fill':'#15273c'}).text='No valid rectangles available'
  return ET.tostring(root,encoding='unicode')
 x0=min(coords[i,'x0']for i in ids);x1=max(coords[i,'x1']for i in ids);y0=min(coords[i,'y0']for i in ids);y1=max(coords[i,'y1']for i in ids)
 scale=min(F(608)/(x1-x0),F(220)/(y1-y0))
 def quant(x):return round(x*1000)
 def fmt(n):return f'{n//1000}.{n%1000:03d}'
 omitted=0
 for i in ids:
  a=quant(16+(coords[i,'x0']-x0)*scale);b=quant(16+(coords[i,'x1']-x0)*scale)
  c=quant(36+(y1-coords[i,'y1'])*scale);d=quant(36+(y1-coords[i,'y0'])*scale)
  if a==b or c==d:omitted+=1;continue
  g=ET.SubElement(root,'g',{'data-rectangle':i})
  ET.SubElement(g,'title').text=i+': '+', '.join(str(coords[i,k])for k in ('x0','y0','x1','y1'))
  ET.SubElement(g,'rect',{'x':fmt(a),'y':fmt(c),'width':fmt(b-a),'height':fmt(d-c),'fill':'none','stroke':'#165e75','stroke-width':'1'})
 ET.SubElement(root,'text',{'x':'16','y':'274','fill':'#15273c','font-size':'12','data-omitted':str(omitted)}).text=f'{omitted} omitted at 0.001 SVG-unit resolution; exact ledger retained'
 return ET.tostring(root,encoding='unicode')
def render(d):
 for p,h in PINS.items():
  if hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
 from rect_csv import export
 raw=export(d);rows=list(csv.reader(io.StringIO(raw,newline=''),strict=True));esc=html.escape
 top='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact abstract rectangle coverage ledger</title><style>body{margin:0;background:#f1f5f9;color:#15273c;font:1rem/1.55 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;padding:1rem;margin:1rem 0;border:1px solid #64748b;border-radius:.6rem}svg{width:100%;height:auto;display:block}h1,h2{line-height:1.25}.scroll{overflow:auto;max-width:100%;border:1px solid #64748b}.scroll:focus{outline:3px solid #165e75;outline-offset:2px}table{border-collapse:collapse;width:100%}th,td{padding:.5rem;text-align:left;border:1px solid #64748b;white-space:pre-wrap;overflow-wrap:anywhere;min-width:5rem}th{background:#165e75;color:#fff}caption{text-align:left;font-weight:bold;padding:.5rem}p{overflow-wrap:anywhere}</style><main><h1>Exact abstract rectangle coverage ledger</h1><p>Declared abstract rectangles only. No physical dimensions or inferred missing geometry.</p><section><h2>Known rectangle preview</h2>'''
 parts=[top,preview(rows),'<p>Equal-aspect preview, quantized to 0.001 SVG units. Overlap outlines may coincide. Full exact ledger below; incomplete rectangles are not drawn.</p></section><section><h2 id="ledger">All literal ledger rows</h2><p>Scope complete, known subset, or unavailable; absent, null, blank, invalid and observed zero stay distinct. Known subset uses its own bounding box, not the unknown full extent. Raw fields use json: prefix. Scroll table to see all columns.</p><div class="scroll" role="region" aria-labelledby="ledger" tabindex="0"><table><caption>All source and result rows</caption><thead><tr>',''.join('<th scope="col">'+esc(v)+'</th>' for v in rows[0]),'</tr></thead><tbody>']
 for row in rows[1:]:parts.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>')
 parts.append('</tbody></table></div></section></main></html>\n');return ''.join(parts)
if __name__=='__main__':
 try:
  from rectangle_coverage import unique,need
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(render(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
