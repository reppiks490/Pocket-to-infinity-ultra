"""Passive normalized mathematical interval nesting preview."""
from fractions import Fraction as F
from html import escape
from portable_csv import export,read_rows
import json,sys
def render(obj):
 data=[r for r in read_rows(export(obj)) if r["kind"]=="record"]
 w=480;h=48+96*len(data)
 out=[f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="ttl desc" viewBox="0 0 {w} {h}"><title id="ttl">Exact interval and decimal grid nesting</title><desc id="desc">Each row is independently normalized to its outer bounds. Approximate pixel geometry is not an absolute numerical or physical scale. Exact values are retained in titles. Separate textual outer, exact and inner labels. No finite mark for undefined or missing.</desc><rect width="{w}" height="{h}" fill="#ffffff"/><g font-family="sans-serif" font-size="12" fill="#17263a"><text x="12" y="22">Per-row normalized intervals (not comparable widths)</text>']
 for i,r in enumerate(data):
  y=48+96*i
  out.append(f'<text x="12" y="{y}">{escape(r["id"])} · {escape(r["operation"])}</text>')
  if r["status"]!="bounded":
   out.append(f'<text x="12" y="{y+22}">{escape(r["status"])} — no finite mark</text>'); continue
  lo,hi=map(F,(r["outer_lower"],r["outer_upper"]))
  def pos(x):return 276 if hi==lo else 100+round(352*(F(x)-lo)/(hi-lo))
  for j,(name,a,b,col) in enumerate((("Outer",r["outer_lower"],r["outer_upper"],"#506275"),("Exact",r["exact_lower"],r["exact_upper"],"#164c99"),("Inner",r["inner_lower"],r["inner_upper"],"#146044"))):
   yy=y+16+20*j
   out.append(f'<text x="12" y="{yy+4}">{name}</text>')
   if a is None or b is None:
    out.append(f'<text x="100" y="{yy+4}">No inner grid point</text>');continue
   x1,x2=pos(a),pos(b);title=f'<title>{name}: {escape(a)} to {escape(b)}</title>'
   if a==b:out.append(f'<circle cx="{x1}" cy="{yy}" r="4" fill="{col}">{title}</circle>')
   else:out.append(f'<line x1="{x1}" x2="{x2}" y1="{yy}" y2="{yy}" stroke="{col}" stroke-width="5" stroke-linecap="round">{title}</line>')
 out.append('</g></svg>');return ''.join(out)+'\n'
if __name__=="__main__":
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError("input too long")
  sys.stdout.write(render(json.loads(raw)))
 except (ValueError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);sys.exit(2)
