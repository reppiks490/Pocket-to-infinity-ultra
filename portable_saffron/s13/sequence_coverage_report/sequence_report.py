"""Static exact count ledger, no script, external assets or prediction."""
import csv,io,json,sys,hashlib,html
from pathlib import Path
PINS={'sequence_csv.py':'ec3aacabd43524e10429c05700e8b1671aa1622d20bc7fb151d3847693203dd6'}
def preview(rows):
 from fractions import Fraction as F
 from xml.etree import ElementTree as ET
 data=[dict(zip(rows[0],r))for r in rows[1:]];q=[r for r in data if r['kind']=='coefficient'];n=len(q)
 root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':'0 0 640 300','role':'img','aria-label':'Approximate signed ordinal coefficient preview; exact ledger below'})
 ET.SubElement(root,'title').text='Complete and known partial coefficients'
 ET.SubElement(root,'rect',{'width':'640','height':'300','fill':'#ffffff'})
 ET.SubElement(root,'text',{'x':'16','y':'22','fill':'#15273c','font-size':'14'}).text='Ordinal coefficients (not time)'
 ET.SubElement(root,'line',{'x1':'16','x2':'624','y1':'145','y2':'145','stroke':'#475569','stroke-width':'1'})
 m=max((abs(F(r['known_sum']))for r in q if r['known_sum']!=''),default=F(0))or F(1)
 def fmt(n):return f'{n//1000}.{n%1000:03d}'
 omitted=0
 for i,r in enumerate(q):
  x=20+round(F(600*i,max(1,n)));step=F(600,n);w=max(2,min(24,int(step)-2));kind=r['status']
  g=ET.SubElement(root,'g',{'data-index':str(i),'data-kind':kind})
  ET.SubElement(g,'title').text=f"{i}: {kind}; known {r['known_sum'] or 'unavailable'}; full {r['full'] or 'unavailable'}"
  if r['known_sum']=='':
   ET.SubElement(g,'text',{'x':str(x),'y':'139','fill':'#15273c','font-size':'10'}).text='?';continue
  v=F(r['known_sum']);height=round(abs(v)*110000/m)
  if height==0:
   if v:omitted+=1;label='~'
   else:label='0'
   if kind=='partial':label+='*'
   ET.SubElement(g,'text',{'x':str(x),'y':'139','fill':'#15273c','font-size':'10'}).text=label;continue
  attrs={'x':str(x),'y':fmt(145000-height if v>0 else 145000),'width':str(w),'height':fmt(height),'fill':'#165e75'if kind=='complete' else 'none','stroke':'#165e75','stroke-width':'1'}
  if kind=='partial':attrs['stroke-dasharray']='3 2'
  ET.SubElement(g,'rect',attrs)
 ET.SubElement(root,'text',{'x':'16','y':'278','fill':'#15273c','font-size':'12','data-omitted':str(omitted)}).text=f'{omitted} nonzero values too small to draw; ~ marks them'
 ET.SubElement(root,'text',{'x':'16','y':'294','fill':'#15273c','font-size':'12'}).text='Solid = complete; dashed or * = partial; ? = unknown; 0 = known zero'
 return ET.tostring(root,encoding='unicode')
def render(d):
 for p,h in PINS.items():
  if hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
 from sequence_csv import export
 raw=export(d);rows=list(csv.reader(io.StringIO(raw,newline=''),strict=True));esc=html.escape
 top='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact abstract coefficient coverage ledger</title><style>body{margin:0;background:#f1f5f9;color:#15273c;font:1rem/1.55 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;padding:1rem;margin:1rem 0;border:1px solid #64748b;border-radius:.6rem}svg{width:100%;height:auto;display:block}h1,h2{line-height:1.25}.scroll{overflow:auto;max-width:100%;border:1px solid #64748b}.scroll:focus{outline:3px solid #165e75;outline-offset:2px}table{border-collapse:collapse;width:100%}th,td{padding:.5rem;text-align:left;border:1px solid #64748b;white-space:pre-wrap;overflow-wrap:anywhere;min-width:5rem}th{background:#165e75;color:#fff}caption{text-align:left;font-weight:bold;padding:.5rem}p{overflow-wrap:anywhere}</style><main><h1>Exact abstract coefficient coverage ledger</h1><p>Declared abstract ordinal coefficients only. No time, physical, or predictive meaning.</p><section><h2>Signed coefficient preview</h2>'''
 parts=[top,preview(rows),'<p>Approximate signed bars share one exact magnitude scale before 0.001 SVG-unit quantization. Partial sums are not full values. Full exact ledger below.</p></section><section><h2 id="ledger">All literal ledger rows</h2><p>Scope complete, known subset, or unavailable; absent, null, blank, invalid and observed zero stay distinct. Known partial sums exclude unobserved pairs; full values are unknown unless all pairs observed. Raw fields use json: prefix. Scroll table to see all columns.</p><div class="scroll" role="region" aria-labelledby="ledger" tabindex="0"><table><caption>All source and result rows</caption><thead><tr>',''.join('<th scope="col">'+esc(v)+'</th>' for v in rows[0]),'</tr></thead><tbody>']
 for row in rows[1:]:parts.append('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>')
 parts.append('</tbody></table></div></section></main></html>\n');return ''.join(parts)
if __name__=='__main__':
 try:
  from sequence_product import unique,need
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(render(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
