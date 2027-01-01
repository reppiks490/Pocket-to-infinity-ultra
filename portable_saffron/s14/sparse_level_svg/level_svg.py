"""Passive normalized abstract equality components and unknown-edge strip."""
from fractions import Fraction as F
import html,json,sys
from sparse_level import evaluate
def coord(x):return str(float(round(x,6)))
def render(o):
 r=evaluate(o);d=r['observed_result'];xs=[F(x['x']) for x in r['records']];lo,hi=xs[0],xs[-1];span=hi-lo
 def pos(x):return F(270) if not span else 60+420*(F(x)-lo)/span
 status='Complete observed function' if r['complete'] else 'Known subset only; complete unknown'
 s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 245" role="img" aria-labelledby="title desc"><title id="title">Abstract equality components</title><desc id="desc">Points and closed intervals on the normalized supplied scalar range. Dashed unknown edges are not inferred. Tiny intervals use a distinct marker; exact endpoints in titles.</desc><rect width="540" height="245" fill="#ffffff"/><g font-family="sans-serif" font-size="14" fill="#172033"><text x="16" y="24">Abstract equality components</text>',f'<text x="16" y="46">{status}</text>',f'<text x="16" y="68">Observed {r["observed"]}/{r["declared"]}; components {d["component_count"]}</text>','<text x="16" y="100">Known equality set</text><path d="M60 128 H480" stroke="#65758b" stroke-width="2"/>']
 for c in d['components']:
  a,b=pos(c['lower']),pos(c['upper']);title=html.escape(c['kind']+' '+c['lower']+' .. '+c['upper'])
  if c['kind']=='point':s.append(f'<circle cx="{coord(a)}" cy="128" r="5" fill="#075985"><title>{title}</title></circle>')
  elif b-a<F(1):
   s.append(f'<path d="M{coord(a)} 123 l5 5 -5 5 -5 -5 Z" fill="#075985"><title>tiny {title}</title></path>')
  else:s.append(f'<rect x="{coord(a)}" y="121" width="{coord(b-a)}" height="14" fill="#075985"><title>{title}</title></rect>')
 s.append('<text x="16" y="165">Unknown edges (dashed)</text><path d="M60 190 H480" stroke="#65758b" stroke-width="1"/>')
 for e in d['edges']:
  if e['status']=='unknown':s.append(f'<path d="M{coord(pos(e["start"]))} 190 H{coord(pos(e["end"]))}" stroke="#9a3412" stroke-dasharray="5 3" stroke-width="4"><title>Unknown edge {e["edge"]}</title></path>')
 s.append('<text x="150" y="227">Normalized abstract scalar range</text>')
 return ''.join(s)+'</g></svg>\n'
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(render(json.loads(b)),end='')
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
