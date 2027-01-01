"""Original passive ordinal component chart; no physical direction."""
import json,sys,html
from fractions import Fraction as F
from sparse_projection import evaluate
def render(o):
 r=evaluate(o);rows=r['records'];maxabs=max((abs(F(x[k])) for x in rows for k in ('projection','residual') if x[k] is not None),default=F(0)) or F(1)
 height=84+len(rows)*44
 out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {height}" role="img" aria-labelledby="title desc"><title id="title">Abstract component comparison</title><desc id="desc">Projection and residual share a signed normalized scale. Missing components have no bars. Exact values in component titles.</desc><rect width="640" height="{height}" fill="#ffffff"/><g font-family="sans-serif" font-size="13" fill="#172033"><text x="12" y="20">Abstract components: projection (P), residual (R)</text><text x="12" y="40">Signed scale; no physical direction. Missing is not zero.</text><path d="M340 52 V{height-8}" stroke="#65758b" stroke-width="2"/>']
 for i,x in enumerate(rows):
  y=58+i*44;out.append(f'<text x="12" y="{y+14}">{html.escape(x["id"])}</text>')
  for j,(key,label,color) in enumerate((('projection','P','#075985'),('residual','R','#9a3412'))):
   yy=y+j*18;val=x[key];out.append(f'<text x="232" y="{yy+12}">{label}</text>')
   if val is None:out.append(f'<text x="356" y="{yy+12}">unavailable</text>');continue
   v=F(val);w=round(240*abs(v)/maxabs,3);title=html.escape(f'{x["id"]} {label}: {val}')
   if v==0:out.append(f'<circle cx="340" cy="{yy+6}" r="4" fill="{color}"><title>{title}</title></circle>')
   elif w==0:out.append(f'<text x="{334 if v<0 else 346}" y="{yy+12}" fill="{color}" text-anchor="{"end" if v<0 else "start"}">tiny<title>{title}</title></text>')
   else:out.append(f'<rect x="{float(340-w) if v<0 else 340}" y="{yy}" width="{float(w)}" height="12" fill="{color}"><title>{title}</title></rect>')
 return ''.join(out)+'</g></svg>\n'
if __name__=='__main__':
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError('input too large')
  print(render(json.loads(b)),end='')
 except (ValueError,UnicodeError,RecursionError) as e:print('invalid input:',e,file=sys.stderr);sys.exit(2)
