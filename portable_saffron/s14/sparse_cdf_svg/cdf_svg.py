"""Passive normalized comparison of two abstract supplied CDFs."""
import html,json,sys
from fractions import Fraction as F
from sparse_cdf import evaluate
def fmt(x):return str(float(round(x,6)))
def render(o):
 r=evaluate(o);d=r['observed_result'] or {};rows=d.get('rows',[]);valid=d.get('cdf_area') is not None
 status='Complete paired data' if r['complete'] else 'Observed paired support only; complete unknown'
 s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 450" role="img" aria-labelledby="title desc"><title id="title">Abstract CDF comparison</title><desc id="desc">Two cumulative series on normalized observed scalar range; exact values are in the report. No curve when either total is zero or unavailable.</desc><rect width="480" height="450" fill="#ffffff"/><g font-family="sans-serif" font-size="14" fill="#172033"><text x="16" y="22">Abstract CDF comparison</text>',f'<text x="16" y="44">{html.escape(status)}</text>',f'<text x="16" y="66">Paired {r["paired"]} / {r["declared"]}</text>','<path d="M60 390 H360 M60 390 V90" stroke="#65758b" stroke-width="2" fill="none"/><text x="44" y="94">1</text><text x="44" y="394">0</text><text x="120" y="432">Normalized observed scalar range</text>']
 if valid:
  low,high=F(rows[0]['point']),F(rows[-1]['point']);span=high-low
  if not span:s.append('<text x="78" y="236">One distinct point; both CDFs reach 1 here.</text>')
  else:
   for k,c,style in [('cdf_a','#075985',''),('cdf_b','#9a3412',' stroke-dasharray="6 4"')]:
    previous=F(0);points=['60,390']
    for row in rows:
     x=60+300*(F(row['point'])-low)/span;y=390-300*F(row[k])
     points.extend([fmt(x)+','+fmt(390-300*previous),fmt(x)+','+fmt(y)])
     previous=F(row[k])
    s.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{c}" stroke-width="3"{style}><title>{k}</title></polyline>')
   s.append('<text x="70" y="112" fill="#075985">A solid</text><text x="230" y="112" fill="#9a3412">B dashed</text>')
 else:s.append('<text x="78" y="236">No defined CDF comparison.</text>')
 return ''.join(s)+'</g></svg>\n'
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(render(json.loads(b)),end='')
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
