"""Passive abstract rounded-total compatibility report."""
import html,json,sys
from sparse_total import evaluate,invalid_constant
def esc(v):return html.escape(str(v),quote=True)
def span(x):
 if x is None:return 'Not available'
 return ('[' if x['lower_closed'] else '(')+x['lower']+', '+x['upper']+(']' if x['upper_closed'] else ')')
def status(r):
 if not r['complete']:return 'Unknown: at least one declared label is unavailable'
 return 'Compatible: at least one possible total exists' if r['complete_compatible'] else 'Incompatible: no possible total intersection'
def render(o):
 r=evaluate(o)
 s=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Abstract rounded-total coverage</title><style>body{margin:0;background:#fff;color:#172033;font:16px/1.55 system-ui,sans-serif}header{background:#172033;color:#ffffff;padding:1.5rem}main{max-width:68rem;margin:auto;padding:1rem}h1,h2{line-height:1.25;overflow-wrap:anywhere}section{border:1px solid #65758b;padding:1rem;margin-bottom:1rem;border-radius:.5rem}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.75rem}dt{font-weight:700}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;min-width:38rem}caption{text-align:left;font-weight:700;padding:.5rem 0}td,th{text-align:left;vertical-align:top;padding:.5rem;border:1px solid #65758b;overflow-wrap:anywhere}thead{background:#172033;color:#ffffff}.scroll{overflow:auto;max-width:100%}.scroll:focus{outline:3px solid #075985}code{white-space:pre-wrap;overflow-wrap:anywhere}p{max-width:75ch}</style></head><body><header><h1>Abstract rounded-total coverage</h1><p>Exact compatible intervals, not recovered source values.</p></header><main>']
 s.append('<section><h2>Coverage and compatibility</h2><p><strong>'+esc(status(r))+'</strong></p><dl>')
 for k,v in [('Declared',r['declared']),('Observed',r['observed']),('Unavailable',r['unavailable'])]+list(r['counts'].items()):
  s.append('<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>')
 s.append('</dl></section><section><h2>Exact intervals</h2><dl>')
 for k,v in [('Observed subtotal only',r['observed_total']),('Reported total label',r['reported_total']),('Complete intersection',r['complete_intersection'])]:
  s.append('<div><dt>'+esc(k)+'</dt><dd>'+esc(span(v))+'</dd></div>')
 s.append('</dl><p>Square brackets include endpoints; parentheses exclude them. No unavailable values are imputed. A possible subtotal is not a measured total.</p></section><section><h2>Declared records</h2><div class="scroll" tabindex="0" role="region" aria-label="Declared record table"><table><caption>Original labels, missingness and exact feasible bounds</caption><thead><tr><th scope="col">ID</th><th scope="col">State</th><th scope="col">Present</th><th scope="col">Raw input (JSON)</th><th scope="col">Label interval</th></tr></thead><tbody>')
 for x in r['records']:
  raw=json.dumps(x['raw'],ensure_ascii=True,sort_keys=True,allow_nan=False)
  cells=[esc(x['id']),esc(x['state']),esc(x['present']),'<code>'+esc(raw)+'</code>',esc(span(x['label']))]
  s.append('<tr>'+''.join('<td>'+v+'</td>' for v in cells)+'</tr>')
 s.append('</tbody></table></div></section><p>Independent supplied abstract scalar labels only. No financial, physical, predictive or actual-value inference. Static report; no native rendering certification.</p></main></body></html>')
 return '\n'.join(s)+'\n'
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('bounded input')
  sys.stdout.buffer.write(render(json.loads(raw,parse_constant=invalid_constant)).encode())
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
