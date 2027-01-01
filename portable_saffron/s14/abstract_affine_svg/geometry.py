"""Static equal-scale abstract point comparison, not a map or physical coordinates."""
import html,json,sys
from fractions import Fraction as F
from affine_csv import export,read_rows
def e(v):return html.escape(str(v),quote=True)
def floor(x):return x.numerator//x.denominator
def render(obj):
 rows=read_rows(export(obj));points=[r for r in rows if r['kind']=='record' and r['detail']];declared=sum(r['kind']=='record' for r in rows)
 before=[(F(r['x']),F(r['y'])) for r in points];after=[(F(r['transformed_x']),F(r['transformed_y'])) for r in points]
 allp=before+after
 if allp:
  lx=min(p[0] for p in allp);hx=max(p[0] for p in allp);ly=min(p[1] for p in allp);hy=max(p[1] for p in allp)
  span=max(hx-lx,hy-ly);span=span if span else F(1);cx=(lx+hx)/2;cy=(ly+hy)/2
 else:span=F(1);cx=cy=F(0)
 xmin=cx-span/2;ymax=cy+span/2
 def xy(p):return 10+floor((p[0]-xmin)*260/span),10+floor((ymax-p[1])*260/span)
 parts=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="410" viewBox="0 0 720 410" role="img" aria-labelledby="title desc"><title id="title">Abstract affine point comparison</title><desc id="desc">Same exact bounds and equal axis scale on both panels, no physical units. Coordinate locations quantized down to pixels. Overlapping markers may hide other points; exact values in titles and ledger. Incomplete points omitted from both panels.</desc><rect width="720" height="410" fill="#ffffff"/><g fill="#17263a" font-family="system-ui,sans-serif" font-size="14"><text x="16" y="22" font-weight="bold">Abstract affine comparison — same scale</text>',f'<text x="16" y="45">Complete {len(points)} / {declared}; excluded {declared-len(points)} incomplete</text>','<text x="16" y="65">Circles: original • Squares: transformed; overlapping pixels possible</text>']
 for idx,(label,coords,x) in enumerate((('Original',before,26),('Transformed',after,386))):
  parts.append(f'<text x="{x}" y="94" font-weight="bold">{label}</text><g transform="translate({x} 107)"><rect width="280" height="280" fill="#f2f6fa" stroke="#506275"/>')
  if not coords:parts.append('<text x="14" y="32">No complete points</text>')
  for p,r in zip(coords,points):
   a,b=xy(p);title=e(f'{r["id"]}: {p[0]}, {p[1]}')
   if idx==0:parts.append(f'<circle cx="{a}" cy="{b}" r="4" fill="#146044"><title>{title}</title></circle>')
   else:parts.append(f'<rect x="{a-4}" y="{b-4}" width="8" height="8" fill="#164c99"><title>{title}</title></rect>')
  parts.append('</g>')
 return ''.join(parts)+'</g></svg>\n'
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError("input too large")
  sys.stdout.write(render(json.loads(b)))
 except (ValueError,UnicodeError,RecursionError) as ex:print("invalid input:",ex,file=sys.stderr);sys.exit(2)
