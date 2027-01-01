"""Passive paired CDF report from typed abstract input."""
import html,json,sys
from sparse_cdf import evaluate
def esc(x):return html.escape('Not available' if x is None else str(x))
def table(caption,headers,rows):
 return '<div class="table" role="region" tabindex="0" aria-label="'+esc(caption)+'"><table><caption>'+esc(caption)+'</caption><thead><tr>'+''.join('<th scope="col">'+esc(k)+'</th>' for k in headers)+'</tr></thead><tbody>'+''.join('<tr><th scope="row">'+esc(r[0])+'</th>'+''.join('<td>'+esc(v)+'</td>' for v in r[1:])+'</tr>' for r in rows)+'</tbody></table></div>'
def render(o):
 r=evaluate(o);d=r['observed_result'] or {};p=r['observed_presentation'] or {}
 summary=[('Declared',r['declared']),('Paired',r['paired']),('Unpaired',r['unpaired']),('Observed status',r['observed_status']),('Complete status',r['complete_status']),('Exact CDF area',d.get('cdf_area')),('Maximum CDF difference',d.get('max_cdf_difference')),('Rounded CDF area',p.get('rounded_cdf_area')),('Area error',p.get('area_error')),('Area error bound',p.get('area_error_bound'))]
 ranks=[[x['point'],x['a'],x['b'],x['cdf_a'],x['cdf_b'],x['difference'],x['next_width'],x['area'],y['rounded_cdf_difference']] for x,y in zip(d.get('rows',[]),p.get('rows',[]))]
 records=[[x['id'],x['point'],x['a_state'],x['b_state'],x['a'],x['b']] for x in r['records']]
 return '<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Abstract paired CDF</title><style>body{font:1rem system-ui,sans-serif;background:#fff;color:#172033;max-width:72rem;margin:auto;padding:1rem}h1{font-size:1.65rem}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:.6rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}.table{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:.55rem;border:1px solid #65758b;overflow-wrap:anywhere;min-width:5rem}thead{background:#172033;color:#fff}p{max-width:65ch}</style><main><h1>Abstract paired CDF</h1><p>Abstract paired support only. Missing weights are not zero; observed result does not establish complete comparison. Either zero total is undefined.</p><h2>Summary</h2><dl>'+''.join('<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>' for k,v in summary)+'</dl><h2>Declared records</h2>'+table('Original record order',['ID','Point','A state','B state','A weight','B weight'],records)+'<h2>Observed support</h2>'+table('Sorted paired support only',['Point','A','B','CDF A','CDF B','Difference','Next width','Exact area','Rounded CDF difference'],ranks)+'<p>Exact values are authoritative. Synthetic abstract arithmetic only, no physical, financial or population inference. Browser, mobile and rendered accessibility not verified.</p></main></html>\n'
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(render(json.loads(b)),end='')
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
