"""Passive exact paired vector report."""
import html,json,sys
from sparse_projection import evaluate
def esc(x):return html.escape('Not available' if x is None else str(x))
def render(obj):
 r=evaluate(obj)
 meta=r['observed_metrics'] or {}; pres=r['observed_presentation'] or {}
 summary=[('Declared',r['declared']),('Paired',r['paired']),('Observed status',r['observed_status']),('Complete status',r['complete_status']),('Coefficient',meta.get('coefficient')),('Orthogonality dot',meta.get('orthogonality_dot')),('Rounded residual drift',pres.get('rounded_residual_dot_exact_axis')),('Drift bound',pres.get('rounded_residual_dot_bound'))]
 headers=['ID','Vector state','Axis state','Vector','Axis','Projection','Residual','Rounded projection','Rounded residual','Reconstruction error']
 cells=[]
 for x in r['records']:
  p=x['presentation'] or {}
  cells.append('<tr><th scope="row">'+esc(x['id'])+'</th>'+''.join('<td>'+esc(v)+'</td>' for v in [x['vector_state'],x['axis_state'],x['vector'],x['axis'],x['projection'],x['residual'],p.get('projection_display'),p.get('residual_display'),p.get('reconstruction_minus_exact')])+'</tr>')
 return '<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Abstract vector decomposition</title><style>body{font:1rem system-ui,sans-serif;background:#fff;color:#172033;max-width:72rem;margin:auto;padding:1rem}h1{font-size:1.65rem}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:.6rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}.table{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:.55rem;border:1px solid #65758b;overflow-wrap:anywhere;min-width:6rem}thead{background:#172033;color:#fff}p{max-width:65ch}</style><main><h1>Abstract vector decomposition</h1><p>Observed paired subspace only. Missing components are not zero. Exact values are authoritative; display rounding may break orthogonality.</p><h2>Summary</h2><dl>'+''.join('<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>' for k,v in summary)+'</dl><h2>Components</h2><div class="table" role="region" aria-label="Component data" tabindex="0"><table><caption>Exact and rounded component records</caption><thead><tr>'+''.join('<th scope="col">'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join(cells)+'</tbody></table></div><p>Abstract arithmetic, no physical interpretation. Local source and fixture only; rendered accessibility and mobile behavior not verified.</p></main></html>\n'
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(render(json.loads(b)),end='')
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
