"""Static synthetic abstract weighted range report, no actual mean inference."""
import html,json,sys
from sparse_weighted import evaluate,invalid_constant
def esc(v):return html.escape(str(v),quote=True)
def span(a,b):return 'Undefined or unavailable' if a is None else '['+a+', '+b+']'
def status(r):return {'unknown':'Complete range unknown: missing labels','undefined':'Complete mean undefined: all weights zero','defined':'Complete conditional range defined'}[r['complete_status']]
def render(o):
 r=evaluate(o);obs=r['observed_range'];d=r['observed_display'];comp=r['complete_range']
 s=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Abstract weighted range coverage</title><style>body{margin:0;background:#fff;color:#172033;font:16px/1.55 system-ui,sans-serif}header{background:#172033;color:#ffffff;padding:1.5rem}main{max-width:68rem;margin:auto;padding:1rem}h1,h2{line-height:1.25;overflow-wrap:anywhere}section{border:1px solid #65758b;padding:1rem;margin-bottom:1rem;border-radius:.5rem}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.75rem}dt{font-weight:700}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;min-width:38rem}caption{text-align:left;font-weight:700;padding:.5rem 0}td,th{text-align:left;vertical-align:top;padding:.5rem;border:1px solid #65758b;overflow-wrap:anywhere}thead{background:#172033;color:#ffffff}.scroll{overflow:auto;max-width:100%}.scroll:focus{outline:3px solid #075985}code{white-space:pre-wrap;overflow-wrap:anywhere}p{max-width:75ch}</style></head><body><header><h1>Abstract weighted range coverage</h1><p>Possible weighted means conditional on positive total weight, not actual means.</p></header><main>']
 s.append('<section><h2>Coverage and conditional range</h2><p><strong>'+esc(status(r))+'</strong></p><dl>')
 for k,v in [('Declared',r['declared']),('Observed',r['observed']),('Unavailable',r['unavailable'])]+list(r['counts'].items()):
  s.append('<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>')
 s.append('</dl></section><section><h2>Observed and complete scope</h2><dl>')
 fields=[('Observed exact range',span(obs['minimum'],obs['maximum']) if obs else 'No observations'),('Observed total weight',span(obs['weight_low'],obs['weight_high']) if obs else 'No observations'),('Zero total possible',obs['zero_total_possible'] if obs else 'Unknown'),('Positive total possible',obs['positive_total_possible'] if obs else 'Unknown'),('Observed outward display',span(d['outward_minimum'],d['outward_maximum'])),('Certified common display',d['certified_display'] if d['certified_display'] is not None else d['display_status']),('Complete exact range',span(comp['minimum'],comp['maximum']) if comp else 'Unknown')]
 for k,v in fields:s.append('<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>')
 s.append('</dl><p>Zero total has no mean. No missing box is imputed, and no actual mean is inferred.</p></section><section><h2>Declared inputs</h2><div class="scroll" tabindex="0" role="region" aria-label="Declared input table"><table><caption>Original input boxes, observed state and exact bounds</caption><thead><tr><th scope="col">ID</th><th scope="col">State</th><th scope="col">Raw input (JSON)</th><th scope="col">Value interval</th><th scope="col">Weight interval</th></tr></thead><tbody>')
 for x in r['records']:
  a=x['parsed'] or {};raw=json.dumps(x['raw'],ensure_ascii=True,sort_keys=True,allow_nan=False)
  cells=[esc(x['id']),esc(x['state']),'<code>'+esc(raw)+'</code>',esc(span(a.get('value_low'),a.get('value_high'))),esc(span(a.get('weight_low'),a.get('weight_high')))]
  s.append('<tr>'+''.join('<td>'+v+'</td>' for v in cells)+'</tr>')
 s.append('</tbody></table></div></section><p>Synthetic non-sensitive independent abstract intervals only; no actual values, probability or predictive inference. Static report, no native rendering certification.</p></main></body></html>')
 return '\n'.join(s)+'\n'
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('bounded input')
  sys.stdout.buffer.write(render(json.loads(raw,parse_constant=invalid_constant)).encode())
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
