"""Passive descriptive concentration report from typed abstract input."""
import html,json,sys
from sparse_concentration import evaluate
def esc(x):return html.escape('Not available' if x is None else str(x))
def table(caption,headers,rows):
 return '<div class="table" role="region" tabindex="0" aria-label="'+esc(caption)+'"><table><caption>'+esc(caption)+'</caption><thead><tr>'+''.join('<th scope="col">'+esc(k)+'</th>' for k in headers)+'</tr></thead><tbody>'+''.join('<tr><th scope="row">'+esc(r[0])+'</th>'+''.join('<td>'+esc(v)+'</td>' for v in r[1:])+'</tr>' for r in rows)+'</tbody></table></div>'
def render(o):
 r=evaluate(o);d=r['observed_result'] or {};p=r['observed_presentation'] or {}
 summary=[('Declared',r['declared']),('Observed',r['observed']),('Unavailable',r['unavailable']),('Observed status',r['observed_status']),('Complete status',r['complete_status']),('Exact Gini',d.get('gini')),('Display Gini',p.get('gini_display')),('Display error',p.get('gini_error')),('Finite-sample maximum',d.get('max_gini'))]
 ranks=[[x['rank'],x['value'],x['population_share'],x['cumulative_share'],y['population_share_display'],y['cumulative_share_display']] for x,y in zip(d.get('rows',[]),p.get('rows',[]))]
 records=[[x['id'],x['state'],x['value']] for x in r['records']]
 return '<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Abstract concentration</title><style>body{font:1rem system-ui,sans-serif;background:#fff;color:#172033;max-width:72rem;margin:auto;padding:1rem}h1{font-size:1.65rem}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:.6rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}.table{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:.55rem;border:1px solid #65758b;overflow-wrap:anywhere;min-width:5rem}thead{background:#172033;color:#fff}p{max-width:65ch}</style><main><h1>Abstract concentration</h1><p>Descriptive equal-weight observations only. Missing values are not zero; observed concentration does not establish complete concentration. Zero total is undefined.</p><h2>Summary</h2><dl>'+''.join('<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>' for k,v in summary)+'</dl><h2>Declared records</h2>'+table('Original record order',['ID','State','Exact value'],records)+'<h2>Observed ranks</h2>'+table('Sorted observed values only',['Rank','Value','Rank share','Cumulative share','Display rank share','Display cumulative share'],ranks)+'<p>Exact values are authoritative. Synthetic abstract arithmetic only, no physical, financial or population inference. Browser, mobile and rendered accessibility not verified.</p></main></html>\n'
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(render(json.loads(b)),end='')
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
