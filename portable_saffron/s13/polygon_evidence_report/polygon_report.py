"""Passive exact polygon report, aspect-preserving source geometry."""
import hashlib,html,json,sys
from pathlib import Path
from fractions import Fraction as F
PINS={'polygon.py':'bf03b935d3c7ed2f21c1b4f3c684bc38ad81497eef44caad34a150768a50acb0','polygon_coverage.py':'7f75fc5bfcdda58e8c5cf25936575d8971777b241046a7eb5ff92d241c639f3d','polygon_csv.py':'0fa6fc116f4a11ae59fb9a76e5fe40df2dad313450d14a1f856af1ba2fa60c14'}
for p,h in PINS.items():
 if hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
from polygon_coverage import audit
from polygon_csv import canon
from polygon import need,unique
def esc(v):return html.escape('—' if v is None else str(v))
def q(v):
 n=(v*1000).numerator//(v*1000).denominator;return f'{n//1000}.{n%1000:03}'
def plot(r):
 pts=[(v['index'],F(v['x_exact']),F(v['y_exact'])) for v in r['vertices'] if v['x_exact'] is not None and v['y_exact'] is not None]
 out=['<svg viewBox="0 0 640 360" width="640" height="360" role="img" aria-labelledby="plot-title plot-desc"><title id="plot-title">Planar coordinate plot</title><desc id="plot-desc">Equal horizontal and vertical mathematical scale. Only a valid complete ring is drawn or filled. Complete observed vertices are marked independently.</desc><rect x="30" y="30" width="580" height="300" fill="#f4f7fa" stroke="#65778b"/>']
 if not pts:
  out.append('<text x="320" y="180" text-anchor="middle" fill="#34455b" font-size="18">No complete vertices</text>')
 else:
  xmin=min(x for _,x,y in pts);xmax=max(x for _,x,y in pts);ymin=min(y for _,x,y in pts);ymax=max(y for _,x,y in pts)
  dx=xmax-xmin;dy=ymax-ymin;factors=[F(560,dx)] if dx else []
  if dy:factors.append(F(280,dy))
  scale=min(factors) if factors else F(1)
  left=F(320)-scale*dx/2;top=F(180)-scale*dy/2
  X=lambda x:left+(x-xmin)*scale;Y=lambda y:top+(ymax-y)*scale
  if r['status']=='valid':
   points=' '.join(q(X(x))+','+q(Y(y)) for _,x,y in pts)
   out.append('<polygon data-valid-ring="true" points="'+points+'" fill="#d6e8e4" stroke="#126654" stroke-width="3" stroke-linejoin="round"/>')
   c=r['measurement']['centroid'];cx,cy=X(F(c['x'])),Y(F(c['y']))
   out.append('<circle data-centroid="true" cx="'+q(cx)+'" cy="'+q(cy)+'" r="5" fill="#8a3218" stroke="#ffffff" stroke-width="1"/>')
  for i,x,y in pts:out.append('<circle data-vertex="'+str(i)+'" cx="'+q(X(x))+'" cy="'+q(Y(y))+'" r="3" fill="#17263a" stroke="#ffffff" stroke-width="1"/>')
 out.append('</svg>');return ''.join(out)
def render(a):
 r=audit(a);m=r['measurement'] or {};digest=hashlib.sha256(canon(r).encode()).hexdigest()
 def card(k,v):return '<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>'
 summary=''.join(card(k,v) for k,v in [('Status',r['status']),('Reason',r['reason']),('Complete vertices',r['vertex_coverage']),('Observed coordinates',r['coordinate_coverage']),('Exact area',m.get('area_exact')),('Orientation',m.get('orientation')),('Centroid',None if not m else m['centroid']['x']+', '+m['centroid']['y'])])
 rows=''.join('<article class="card"><h3>Vertex '+str(v['index'])+'</h3><dl>'+card('x state',v['x_state'])+card('x exact',v['x_exact'])+card('y state',v['y_state'])+card('y exact',v['y_exact'])+card('Reported values',canon(v['reported']))+'</dl></article>' for v in r['vertices'])
 style="""*{box-sizing:border-box}body{margin:0;background:#eaf0f5;color:#17263a;font:1rem/1.5 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:clamp(1rem,4vw,3rem)}header{background:#17263a;color:#fff;border-radius:1rem;padding:1.5rem}h1{font-size:clamp(1.6rem,4vw,2.6rem);line-height:1.2}.panel,.card{background:#fff;border:1px solid #8999a8;border-radius:.8rem;padding:1rem;min-width:0}.grid,.panel dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:1rem}dt{font-weight:700;color:#34455b}dd{margin:0;overflow-wrap:anywhere}h3{color:#126654}svg{display:block;width:100%;max-width:640px;height:auto;margin:auto}.digest{overflow-wrap:anywhere;font-family:monospace}footer{margin-top:2rem;border-top:1px solid #8999a8}@media print{body{background:white}header{background:white;color:#17263a;border:1px solid #8999a8}.card{break-inside:avoid}}"""
 return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Planar polygon evidence</title><style>'+style+'</style></head><body><main><header><p>POCKET / SAFFRON • SYNTHETIC DESIGN</p><h1>Planar polygon evidence</h1><p>Exact abstract coordinates; no physical or geographic inference.</p></header><section aria-labelledby="summary"><h2 id="summary">Measurement and coverage</h2><div class="panel"><dl>'+summary+'</dl></div></section><section aria-labelledby="chart"><h2 id="chart">Equal-scale plot</h2><div class="panel">'+plot(r)+'<p>'+('Valid ring; rust marker is centroid, not guaranteed to lie inside a concave shape.' if r['status']=='valid' else 'No polygon inferred. Only complete observed vertices are shown.')+'</p><p>Coordinates quantized to 0.001 SVG unit; close vertices may visually coincide. Exact values follow.</p></div></section><section aria-labelledby="vertices"><h2 id="vertices">Exact vertices</h2><div class="grid">'+rows+'</div></section><footer><h2>Content integrity</h2><p class="digest">sha256:'+digest+'</p><p>Digest identifies content only. Actual browser, physical print and installed host unverified.</p></footer></main></body></html>\n'
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound');sys.stdout.buffer.write(render(json.loads(s,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
