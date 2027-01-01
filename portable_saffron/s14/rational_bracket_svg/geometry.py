"""Passive relative rational-bracket geometry, independently scaled per row."""
from fractions import Fraction as F
from html import escape
import json,sys
from rational_csv import export,read_rows
def render(obj):
 records=[r for r in read_rows(export(obj)) if r["kind"]=="record"]
 width=500;height=44+48*len(records)
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="ttl desc" viewBox="0 0 {width} {height}"><title id="ttl">Exact position inside rational brackets</title><desc id="desc">Independent row scales, not comparable widths. Dot is exact value; endpoints are lower and upper admissible rational values. Equal endpoints use center dot. Missing rows have no line or dot.</desc><rect width="{width}" height="{height}" fill="#ffffff"/><g font-family="sans-serif" font-size="13" fill="#17263a"><text x="15" y="20">Relative position within each exact bracket</text>']
 for i,r in enumerate(records):
  y=44+i*48; k=escape(r["id_or_metric"]);state=r["state"]
  s.append(f'<text x="15" y="{y}">{k}</text>')
  if state!="observed":
   s.append(f'<text x="70" y="{y+16}">{escape(state)} — no bracket</text>');continue
  a,b,x=map(F,(r["lower"],r["upper"],r["exact"]))
  # Positions 70..470, round exact fractional coordinate to integer pixels.
  pos=270 if a==b else 70+round(F(400)*(x-a)/(b-a))
  if a!=b:s.append(f'<line x1="70" x2="470" y1="{y+13}" y2="{y+13}" stroke="#506275" stroke-width="3"/>')
  else:s.append(f'<text x="15" y="{y+17}">Exact match</text>')
  s.append(f'<circle cx="{pos}" cy="{y+13}" r="6" fill="#146044" stroke="#17263a"><title>Lower {escape(str(a))}; exact {escape(str(x))}; upper {escape(str(b))}</title></circle>')
 s.append('</g></svg>');return ''.join(s)+'\n'
if __name__=="__main__":
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError("input too long")
  sys.stdout.write(render(json.loads(raw)))
 except (ValueError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);sys.exit(2)
