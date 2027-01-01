"""Static synthetic abstract count-label coverage report."""
import html,json,sys
from sparse_count import evaluate,invalid_constant
def esc(v):return html.escape(str(v),quote=True)
def span(a,b):return 'Not available' if a is None else f'{a}–{b}'
def status(r):
 if not r['complete']:return 'Unknown: at least one declared label is unavailable'
 return 'Compatible abstract partition' if r['complete_compatible'] else 'Incompatible abstract partition'
def render(o):
 r=evaluate(o)
 p={x['id']:x for x in r['complete_partition']['categories']} if r['complete_partition'] else {}
 s=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Abstract category coverage</title><style>body{margin:0;background:#fff;color:#172033;font:16px/1.55 system-ui,sans-serif}header{background:#172033;color:#ffffff;padding:1.5rem}main{max-width:68rem;margin:auto;padding:1rem}h1,h2{line-height:1.25;overflow-wrap:anywhere}section{border:1px solid #65758b;padding:1rem;margin-bottom:1rem;border-radius:.5rem}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,12rem),1fr));gap:.75rem}dt{font-weight:700}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;min-width:38rem}caption{text-align:left;font-weight:700;padding:.5rem 0}td,th{text-align:left;vertical-align:top;padding:.5rem;border:1px solid #65758b;overflow-wrap:anywhere}thead{background:#172033;color:#ffffff}.scroll{overflow:auto;max-width:100%}.scroll:focus{outline:3px solid #075985}code{white-space:pre-wrap;overflow-wrap:anywhere}p{max-width:75ch}</style></head><body><header><h1>Abstract category coverage</h1><p>Possible integer ranges, not actual counts.</p></header><main>']
 s.append('<section><h2>Coverage and compatibility</h2><p><strong>'+esc(status(r))+'</strong></p><dl>')
 for k,v in [('Denominator',r['denominator']),('Declared',r['declared']),('Observed',r['observed']),('Unavailable',r['unavailable']),('Impossible labels',r['impossible_labels'])]+list(r['counts'].items()):
  s.append('<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>')
 s.append('</dl><p>Independent observed possible subtotal: '+esc(span(r['observed_minimum_sum'],r['observed_maximum_sum']))+'. No missing count is inferred.</p></section>')
 s.append('<section><h2>Declared categories</h2><div class="scroll" tabindex="0" role="region" aria-label="Declared category table"><table><caption>Original labels and possible integer ranges</caption><thead><tr><th scope="col">ID</th><th scope="col">State</th><th scope="col">Raw input (JSON)</th><th scope="col">Independent range</th><th scope="col">Complete partition range</th></tr></thead><tbody>')
 for x in r['records']:
  v=x['range'];q=p.get(x['id'],{});raw=json.dumps(x['raw'],ensure_ascii=True,sort_keys=True,allow_nan=False)
  independent='Impossible label' if v and not v['compatible'] else span(v['minimum'],v['maximum']) if v else 'Not available'
  constrained=span(q.get('partition_minimum'),q.get('partition_maximum'))
  cells=[esc(x['id']),esc(x['state']),'<code>'+esc(raw)+'</code>',esc(independent),esc(constrained)]
  s.append('<tr>'+''.join('<td>'+v+'</td>' for v in cells)+'</tr>')
 s.append('</tbody></table></div></section><p>Synthetic non-sensitive abstract categories only. Ranges are compatible possibilities, not actual counts or individual inference. Complete compatibility assumes disjoint exhaustive categories; unknown where data is unavailable. Static report; no native rendering certification.</p></main></body></html>')
 return '\n'.join(s)+'\n'
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('bounded input')
  sys.stdout.buffer.write(render(json.loads(raw,parse_constant=invalid_constant)).encode())
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
