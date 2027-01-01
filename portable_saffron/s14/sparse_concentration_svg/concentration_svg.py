"""Passive normalized cumulative share chart for supplied abstract observations."""
import json,sys,html
from fractions import Fraction as F
from sparse_concentration import evaluate
from concentration_display import fixed
def coord(v):return str(float(round(v,6)))
def render(o):
 r=evaluate(o);d=r['observed_result'] or {};defined=d.get('gini') is not None
 status='Complete observed data' if r['complete'] else 'Observed subset only; complete unknown'
 label=("Gini ≈ "+fixed(F(d["gini"]),3,"half_even")) if defined else r["observed_status"]
 exact=html.escape(str(d.get("gini"))) if defined else html.escape(r["observed_status"])
 s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 440" role="img" aria-labelledby="title desc"><title id="title">Abstract cumulative share curve</title><desc id="desc">Sorted observed equal-weight values. Diagonal is equal share. Missing is not zero; no curve for undefined total.</desc><rect width="480" height="440" fill="#ffffff"/><g font-family="sans-serif" font-size="14" fill="#172033"><text x="20" y="22">Abstract cumulative share</text>',f'<text x="20" y="44">{html.escape(status)}</text>',f'<text x="20" y="66">Observed {r["observed"]} / {r["declared"]}; {html.escape(label)}<title>{exact}</title></text>','<path d="M60 380 H360 V80" fill="none" stroke="#65758b" stroke-width="2"/><path d="M60 380 V80 H360" fill="none" stroke="#65758b" stroke-width="2"/><text x="60" y="400">0</text><text x="355" y="400">1</text><text x="40" y="84">1</text><text x="170" y="426">Observed rank share</text>']
 if defined:
  s.append('<path d="M60 380 L360 80" stroke="#65758b" stroke-width="2" stroke-dasharray="5 4" fill="none"/>')
  pts=['60,380']
  for row in d['rows']:
   x=F(row['population_share']);y=F(row['cumulative_share']);pts.append(coord(60+300*x)+','+coord(380-300*y))
  s.append('<polyline points="'+' '.join(pts)+'" fill="none" stroke="#075985" stroke-width="3"><title>Observed cumulative share</title></polyline>')
  s.append('<text x="72" y="105" fill="#075985">Observed curve</text>')
 else:s.append('<text x="80" y="220">No defined curve for zero or missing total.</text>')
 return ''.join(s)+'</g></svg>\n'
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(render(json.loads(b)),end='')
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
