"""Static exact count ledger, no script, external assets or prediction."""
import csv,io,json,sys,hashlib,html
from pathlib import Path
PINS={'poly_csv.py':'bfa1a41b2820c7fa3d83e8364ce2bdd9e702ba9d8e7b72ad2d10fd50324363f5'}
def preview(rows):
 from xml.etree import ElementTree as ET
 q=[dict(zip(rows[0],r)) for r in rows[1:] if r[0]=='query'];n=len(q);height=48+42*((n+7)//8)
 scope=q[0]['scope'] if q else 'no queries'
 root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':f'0 0 640 {height}','role':'img','aria-label':f'{scope}; {n} requested query statuses'})
 ET.SubElement(root,'title').text=f'{scope}: {n} queries'
 ET.SubElement(root,'desc').text='Tiles in request order, not numeric scale. N node, I interpolated, O outside, ? unavailable.'
 ET.SubElement(root,'rect',{'width':'640','height':str(height),'fill':'#ffffff'})
 ET.SubElement(root,'text',{'x':'16','y':'22','fill':'#15273c','font-size':'14'}).text=f'{scope}: {n} queries'
 codes={'node':('N','#165e75'),'interpolated':('I','#1e40af'),'outside_declared_nodes':('O','#475569'),'unavailable':('?','#475569')}
 for i,r in enumerate(q):
  code,color=codes[r['status']];x=16+76*(i%8);y=32+42*(i//8)
  g=ET.SubElement(root,'g',{'data-query':str(i),'data-status':r['status']})
  ET.SubElement(g,'title').text=f"Query {i+1}: x={r['x']}, {r['status']}; y={r['y'] or 'unavailable'}"
  ET.SubElement(g,'rect',{'x':str(x),'y':str(y),'width':'68','height':'34','rx':'4','fill':color})
  ET.SubElement(g,'text',{'x':str(x+8),'y':str(y+22),'fill':'#ffffff','font-size':'13'}).text=f'{i+1} {code}'
 return ET.tostring(root,encoding='unicode')
def render(d):
 for p,h in PINS.items():
  if hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
 from poly_csv import export
 raw=export(d);rows=list(csv.reader(io.StringIO(raw,newline=''),strict=True));esc=html.escape
 top='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact polynomial node ledger</title><style>body{margin:0;background:#f1f5f9;color:#15273c;font:1rem/1.55 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;padding:1rem;margin:1rem 0;border:1px solid #64748b;border-radius:.6rem}svg{width:100%;height:auto;display:block}h1,h2{line-height:1.25}.scroll{overflow:auto;max-width:100%;border:1px solid #64748b}.scroll:focus{outline:3px solid #165e75;outline-offset:2px}table{border-collapse:collapse;width:100%}th,td{padding:.5rem;text-align:left;border:1px solid #64748b;white-space:pre-wrap;overflow-wrap:anywhere;min-width:5rem}th{background:#165e75;color:#fff}caption{text-align:left;font-weight:bold;padding:.5rem}p{overflow-wrap:anywhere}</style><main><h1>Exact polynomial node ledger</h1><p>Declared abstract nodes only. No prediction, extrapolation, or reconstruction of missing nodes.</p><section><h2>Requested query status</h2>'''
 parts=[top,preview(rows),'<p>Each tile is one requested query in input order, not a graph or numeric axis. N = exact node; I = interpolated; O = outside; ? = unavailable. Full exact ledger below.</p></section><section><h2 id="ledger">All literal ledger rows</h2><p>Scope complete, known subset, or unavailable; absent, null, blank, invalid and observed zero stay distinct. Known subset is a different polynomial, not a reconstruction of missing nodes. Raw fields use json: prefix. Scroll table to see all columns.</p><div class="scroll" role="region" aria-labelledby="ledger" tabindex="0"><table><caption>All source and result rows</caption><thead><tr>',''.join('<th scope="col">'+esc(v)+'</th>' for v in rows[0]),'</tr></thead><tbody>']
 for row in rows[1:]:parts.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>')
 parts.append('</tbody></table></div></section></main></html>\n');return ''.join(parts)
if __name__=='__main__':
 try:
  from poly_interp import unique,need
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(render(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
