"""Passive abstract weighted-mean interval diagram; no actual mean shown."""
from fractions import Fraction as F
from html import escape
from sparse_weighted import evaluate,invalid_constant
import json,sys
def pair(r):
 return (r['minimum'],r['maximum']) if r and r['minimum'] is not None else None
def render(o):
 r=evaluate(o);a=pair(r['observed_range']);b=pair(r['complete_range']);d=r['observed_display']
 c=(d['outward_minimum'],d['outward_maximum']) if d['outward_minimum'] is not None else None
 items=[('Observed exact range',a,'#075985'),('Observed outward enclosure',c,'#9a3412'),('Complete exact range',b,'#172033')]
 vals=[F(x) for _,p,_ in items if p for x in p];lo,hi=(min(vals),max(vals)) if vals else (F(0),F(0))
 def pos(v):return 470 if lo==hi else 280+int((F(v)-lo)*380/(hi-lo))
 s=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="258" viewBox="0 0 720 258" role="img" aria-labelledby="title desc">','<title id="title">Abstract weighted mean possible ranges</title>','<desc id="desc">Conditional positive total weight; exact observed and complete possible ranges and outward decimal enclosure. No actual mean. Exact bounds in titles; missing range text.</desc>','<rect width="720" height="258" fill="#ffffff"/>','<g font-family="system-ui,sans-serif" font-size="14" fill="#172033">','<text x="22" y="27" font-size="18" font-weight="bold">Abstract weighted mean possible ranges</text>','<text x="22" y="50">Exact range</text><text x="170" y="50" fill="#9a3412">Outward enclosure</text>']
 for i,(name,p,color) in enumerate(items):
  y=84+44*i;s.append(f'<text x="22" y="{y+4}">{name}</text>')
  if p is None:
   msg='Unknown (missing inputs)' if i==2 and not r['complete'] else 'Undefined or no observations'
   s.append(f'<text x="280" y="{y+4}">{msg}</text>');continue
  x,z=map(pos,p);s.append(f'<g><title>{escape(name+": ["+p[0]+", "+p[1]+"]")}</title>')
  s.append(f'<line x1="280" y1="{y}" x2="660" y2="{y}" stroke="#65758b" stroke-dasharray="4 6"/>')
  if F(p[0])==F(p[1]):s.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>')
  elif x==z:s.append(f'<path d="M{x} {y-5} l5 5 -5 5 -5 -5 Z" fill="#ffffff" stroke="{color}" stroke-width="2"><title>Nonzero interval below diagram resolution</title></path>')
  else:s.append(f'<line x1="{x}" y1="{y}" x2="{z}" y2="{y}" stroke="{color}" stroke-width="4"/><circle cx="{x}" cy="{y}" r="4" fill="{color}"/><circle cx="{z}" cy="{y}" r="4" fill="{color}"/>')
  s.append('</g>')
 obs=r['observed_range']
 msg='Zero total possible: '+str(obs['zero_total_possible']) if obs else 'Zero total possible: unknown'
 s.append(f'<text x="22" y="224">{msg}; mean requires positive total.</text><text x="22" y="246" font-size="12">Diamond: nonzero below resolution. Synthetic abstract possible ranges, not actual values.</text></g></svg>')
 return '\n'.join(s)+'\n'
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('bounded input')
  sys.stdout.buffer.write(render(json.loads(raw,parse_constant=invalid_constant)).encode())
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
