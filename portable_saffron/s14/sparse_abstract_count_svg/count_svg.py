"""Static synthetic abstract possible integer count bounds; not actual counts."""
import json,sys
from html import escape
from sparse_count import evaluate,invalid_constant
def render(o):
 r=evaluate(o);n=r['denominator'];height=110+42*len(r['records'])
 p={x['id']:x for x in r['complete_partition']['categories']} if r['complete_partition'] else {}
 def pos(k):return 280+k*390//n
 def mark(name,a,b,y,color):
  if a is None:return ''
  x,z=pos(a),pos(b);title=escape(name+f': {a}–{b}')
  if a==b:return f'<g><title>{title}</title><circle cx="{x}" cy="{y}" r="4" fill="{color}"/></g>'
  if x==z:return f'<g><title>{title}; nonzero below resolution</title><path d="M{x} {y-5} l5 5 -5 5 -5 -5 Z" fill="#ffffff" stroke="{color}" stroke-width="2"/></g>'
  return f'<g><title>{title}</title><line x1="{x}" y1="{y}" x2="{z}" y2="{y}" stroke="{color}" stroke-width="3"/><circle cx="{x}" cy="{y}" r="3" fill="{color}"/><circle cx="{z}" cy="{y}" r="3" fill="{color}"/></g>'
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{height}" viewBox="0 0 720 {height}" role="img" aria-labelledby="title desc">','<title id="title">Abstract category count compatibility</title>','<desc id="desc">Independent and complete partition possible integer ranges, not actual counts. Missing or impossible labels have text instead of a mark. Exact bounds in row titles.</desc>',f'<rect width="720" height="{height}" fill="#ffffff"/>','<g font-family="system-ui,sans-serif" font-size="14" fill="#172033">','<text x="22" y="25" font-size="18" font-weight="bold">Abstract category count compatibility</text>','<text x="22" y="49" fill="#075985">Independent range</text><text x="240" y="49" fill="#9a3412">Complete partition range</text>']
 for i,x in enumerate(r['records']):
  y=78+42*i;v=x['range'];q=p.get(x['id'],{});name=escape(x['id'])
  # The schema permits 40 characters; split long labels rather than overlap the plot.
  s.append(f'<text x="22" y="{y}">{name[:22]}</text>')
  if len(name)>22:s.append(f'<text x="22" y="{y+14}" font-size="11">{name[22:]}</text>')
  if not v or not v['compatible']:
   s.append(f'<text x="280" y="{y}">{escape(x["state"] if not v else "Impossible label")}</text>');continue
  s.append(f'<line x1="280" y1="{y}" x2="670" y2="{y}" stroke="#65758b" stroke-dasharray="3 6"/>')
  s.append(mark('Independent',v['minimum'],v['maximum'],y-5,'#075985'))
  s.append(mark('Complete partition',q.get('partition_minimum'),q.get('partition_maximum'),y+7,'#9a3412'))
 s.append(f'<text x="22" y="{height-12}" font-size="12">Synthetic categories only; range bounds are not actual values. Diamond: below diagram resolution.</text></g></svg>')
 return '\n'.join(s)+'\n'
if __name__=='__main__':
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError('bounded input')
  sys.stdout.buffer.write(render(json.loads(raw,parse_constant=invalid_constant)).encode())
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
