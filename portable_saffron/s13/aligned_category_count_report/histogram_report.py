"""Static exact count ledger, no script, external assets or prediction."""
import csv,io,json,sys,hashlib,html
from pathlib import Path
PINS={'histogram_csv.py':'4f55966f054f9f78d4ca6940fdbc6521529f5f4efc59284788e189d8dbfa26b9'}
def preview(rows):
 from fractions import Fraction as F
 from xml.etree import ElementTree as ET
 data=[dict(zip(rows[0],r))for r in rows[1:]];cats=[r for r in data if r['kind']=='category'];shown=cats[:64];n=len(shown);status=data[0]['scope'];height=48+42*((n+7)//8)
 root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':f'0 0 640 {height}','role':'img','aria-label':f'{status}; first {n} of {len(cats)} declared categories'})
 ET.SubElement(root,'title').text=f'{status}: first {n} of {len(cats)} categories'
 ET.SubElement(root,'desc').text='Ordinal category positions. + larger right share, - smaller right share, = equal share, ? unavailable. Subset shares are separately normalized, not full shares.'
 ET.SubElement(root,'rect',{'width':'640','height':str(height),'fill':'#ffffff'})
 ET.SubElement(root,'text',{'x':'16','y':'22','fill':'#15273c','font-size':'14'}).text=f'{status}: first {n} of {len(cats)} categories'
 for i,c in enumerate(shown):
  x=16+76*(i%8);y=32+42*(i//8)
  if c['share_difference']=='':code,color='?','#475569'
  else:
   delta=F(c['share_difference']);code,color=('+','#1e40af')if delta>0 else ('-','#165e75')if delta<0 else ('=','#374151')
  g=ET.SubElement(root,'g',{'data-category':str(i),'data-code':code})
  ET.SubElement(g,'title').text=f"{c['id']}: {c['scope']}; share difference {c['share_difference'] or 'unavailable'}"
  ET.SubElement(g,'rect',{'x':str(x),'y':str(y),'width':'68','height':'34','rx':'4','fill':color})
  ET.SubElement(g,'text',{'x':str(x+8),'y':str(y+22),'fill':'#ffffff','font-size':'13'}).text=f'{i+1} {code}'
 return ET.tostring(root,encoding='unicode')
def render(d):
 for p,h in PINS.items():
  if hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
 from histogram_csv import export
 raw=export(d);rows=list(csv.reader(io.StringIO(raw,newline=''),strict=True));esc=html.escape
 top='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact aligned category count ledger</title><style>body{margin:0;background:#f1f5f9;color:#15273c;font:1rem/1.55 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;padding:1rem;margin:1rem 0;border:1px solid #64748b;border-radius:.6rem}svg{width:100%;height:auto;display:block}h1,h2{line-height:1.25}.scroll{overflow:auto;max-width:100%;border:1px solid #64748b}.scroll:focus{outline:3px solid #165e75;outline-offset:2px}table{border-collapse:collapse;width:100%}th,td{padding:.5rem;text-align:left;border:1px solid #64748b;white-space:pre-wrap;overflow-wrap:anywhere;min-width:5rem}th{background:#165e75;color:#fff}caption{text-align:left;font-weight:bold;padding:.5rem}p{overflow-wrap:anywhere}</style><main><h1>Exact aligned category count ledger</h1><p>Declared abstract category counts only. No prediction, inferred missing zero or personal classification.</p><section><h2>Ordinal category share direction</h2>'''
 parts=[top,preview(rows),'<p>First 64 declared categories at most, ordinal order only. + = larger right share; - = smaller right share; = = equal share; ? = unavailable. Full exact ledger below.</p></section><section><h2 id="ledger">All literal ledger rows</h2><p>Scope complete, known subset, or unavailable; absent, null, blank, invalid and observed zero stay distinct. Paired subset shares are renormalized separately, not full-table shares. Raw fields use json: prefix. Scroll table to see all columns.</p><div class="scroll" role="region" aria-labelledby="ledger" tabindex="0"><table><caption>All source and result rows</caption><thead><tr>',''.join('<th scope="col">'+esc(v)+'</th>' for v in rows[0]),'</tr></thead><tbody>']
 for row in rows[1:]:parts.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>')
 parts.append('</tbody></table></div></section></main></html>\n');return ''.join(parts)
if __name__=='__main__':
 try:
  from histogram_compare import unique,need
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(render(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
