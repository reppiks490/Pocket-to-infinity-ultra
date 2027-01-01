"""Passive abstract scalar interval diagram; coordinates normalized with exact arithmetic."""
from fractions import Fraction as F
from html import escape
from sparse_total import evaluate,invalid_constant
import json,sys
def label(x):
 if x is None:return 'Not available'
 return ('[' if x['lower_closed'] else '(')+x['lower']+', '+x['upper']+(']' if x['upper_closed'] else ')')
def render(o):
 r=evaluate(o);items=[('Observed subtotal only',r['observed_total'],'#075985'),('Reported total label',r['reported_total'],'#9a3412'),('Complete intersection',r['complete_intersection'],'#172033')]
 all_bounds=[F(x[k]) for _,x,_ in items if x for k in ('lower','upper')]
 lo,hi=min(all_bounds),max(all_bounds)
 def pos(v):return 450 if lo==hi else 260+int((F(v)-lo)*380/(hi-lo))
 s=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="236" viewBox="0 0 720 236" role="img" aria-labelledby="title desc">','<title id="title">Abstract rounded-total interval comparison</title>','<desc id="desc">Normalized interval extent; hollow endpoints excluded, filled endpoints included. Exact values in each row title. Missing or incompatible complete intersections are not plotted.</desc>','<rect width="720" height="236" fill="#ffffff"/>','<g font-family="system-ui,sans-serif" font-size="14" fill="#172033">','<text x="24" y="26" font-size="18" font-weight="bold">Abstract rounded-total compatibility</text>']
 for i,(name,x,color) in enumerate(items):
  y=68+i*48
  s.append(f'<text x="24" y="{y+5}">{escape(name)}</text>')
  if x is None:
   msg='Unknown (missing labels)' if not r['complete'] else 'No compatible total'
   if i==0:msg='No observed labels'
   s.append(f'<text x="260" y="{y+5}" fill="#172033">{msg}</text>');continue
  a,b=pos(x['lower']),pos(x['upper']);same=F(x['lower'])==F(x['upper'])
  s.append(f'<g><title>{escape(name+": "+label(x))}</title>')
  s.append(f'<line x1="260" y1="{y}" x2="640" y2="{y}" stroke="#65758b" stroke-width="1" stroke-dasharray="4 7"/>')
  if same:s.append(f'<circle cx="{a}" cy="{y}" r="5" fill="{color}" />')
  elif a==b:
   s.append(f'<path d="M {a} {y-6} l 6 6 -6 6 -6 -6 Z" fill="white" stroke="{color}" stroke-width="2"><title>Nonzero interval below diagram resolution</title></path>')
  else:
   s.append(f'<line x1="{a}" y1="{y}" x2="{b}" y2="{y}" stroke="{color}" stroke-width="3"/>')
   for p,k in ((a,'lower_closed'),(b,'upper_closed')):
    s.append(f'<circle cx="{p}" cy="{y}" r="5" stroke="{color}" stroke-width="2" fill="{color if x[k] else "#ffffff"}"/>')
  s.append('</g>')
 s.append('<text x="24" y="222" font-size="12">Hollow: excluded; filled: included; diamond: nonzero below resolution. Not measured values.</text></g></svg>')
 return '\n'.join(s)+'\n'
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('bounded input')
  sys.stdout.buffer.write(render(json.loads(raw,parse_constant=invalid_constant)).encode())
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
