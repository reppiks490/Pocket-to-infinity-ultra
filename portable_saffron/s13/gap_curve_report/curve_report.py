"""Passive exact gap-aware curve report with source-level plot geometry."""
import hashlib,html,json,sys
from pathlib import Path
from fractions import Fraction as F
PINS={'curve.py':'3776966646359e6d92185182e18fc63fab16e939dede076e2287f6f5cac4f742','curve_gap.py':'f72482631c13660890c0d2c4254c02a907ffae59892631fa597df078cf626156','curve_csv.py':'9995ef3fdb03b38107ce843e1a2832c0c4f603adac843e7afaf8ad244e486085'}
for p,h in PINS.items():
 if hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
from curve_gap import audit
from curve import need,unique
from curve_csv import canon
def esc(x):return html.escape('—' if x is None else str(x))
def quant(x):
 q=(x*1000).numerator//(x*1000).denominator
 return f'{q//1000}.{q%1000:03}'
def plot(r):
 xs=[F(p['x_exact']) for p in r['points']];ys=[None if p['y_exact'] is None else F(p['y_exact']) for p in r['points']]
 known=[y for y in ys if y is not None]
 x=lambda q:F(40)+560*(q-xs[0])/(xs[-1]-xs[0])
 def y(q):
  lo,hi=min(known),max(known)
  return F(285,2) if hi==lo else F(250)-215*(q-lo)/(hi-lo)
 out=['<svg viewBox="0 0 640 285" width="640" height="285" role="img" aria-labelledby="plot-title plot-desc"><title id="plot-title">Observed curve segments</title><desc id="plot-desc">Teal lines connect consecutive observed nodes only. Shaded, dashed-outline regions are missing endpoints. Exact values are listed below.</desc><rect x="40" y="35" width="560" height="215" fill="#f4f7fa" stroke="#65778b"/>']
 for i,s in enumerate(r['segments']):
  x0,x1=x(xs[i]),x(xs[i+1])
  if s['state']=='gap':out.append(f'<rect data-gap="{i}" x="{quant(x0)}" y="35" width="{quant(x1-x0)}" height="215" fill="#dce4ec" stroke="#34455b" stroke-width="1" stroke-dasharray="4 3"/>')
  else:out.append(f'<line data-covered="{i}" x1="{quant(x0)}" y1="{quant(y(ys[i]))}" x2="{quant(x1)}" y2="{quant(y(ys[i+1]))}" stroke="#126654" stroke-width="4" stroke-linecap="round"/>')
 for i,q in enumerate(ys):
  if q is not None:out.append(f'<circle data-node="{i}" cx="{quant(x(xs[i]))}" cy="{quant(y(q))}" r="4" fill="#17263a" stroke="#ffffff" stroke-width="1"/>')
 if not known:out.append('<text x="320" y="142" text-anchor="middle" fill="#34455b" font-size="18">No observed values</text>')
 out.append('</svg>');return ''.join(out)
def render(a):
 r=audit(a);s=r['summary'];digest=hashlib.sha256(canon(r).encode()).hexdigest()
 def card(k,v):return '<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>'
 summary=''.join(card(k,v) for k,v in [('Covered fraction',s['coverage']),('Domain width',s['domain_width']),('Covered width',s['covered_width']),('Partial area',s['known_area']),('Full area',s['full_area'])])
 points=''.join('<article class="card"><h3>Node '+str(i)+'</h3><dl>'+card('x',p['x_exact'])+card('State',p['state'])+card('Exact y',p['y_exact'])+card('Reported literal',canon(p['reported_y']) if 'reported_y' in p else None)+'</dl></article>' for i,p in enumerate(r['points']))
 style="""*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#eaf0f5;color:#17263a;font:1rem/1.5 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:clamp(1rem,4vw,3rem)}header{background:#17263a;color:white;border-radius:1rem;padding:1.5rem}h1{font-size:clamp(1.6rem,4vw,2.6rem);line-height:1.2}.panel,.card{background:white;border:1px solid #8999a8;border-radius:.8rem;padding:1rem;min-width:0}.grid,.panel dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:1rem}dt{font-weight:700;color:#34455b}dd{margin:0;overflow-wrap:anywhere}h3{color:#126654}svg{display:block;width:100%;max-width:640px;height:auto;margin:auto}.digest{overflow-wrap:anywhere;font-family:monospace}footer{margin-top:2rem;border-top:1px solid #8999a8}@media print{body{background:white}header{background:white;color:#17263a;border:1px solid #8999a8}.card{break-inside:avoid}}"""
 return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Gap-aware curve</title><style>'+style+'</style></head><body><main><header><p>POCKET / SAFFRON • ORDINARY DATA</p><h1>Gap-aware curve</h1><p>Synthetic coordinates only. No interpolation across missing endpoints.</p></header><section aria-labelledby="summary"><h2 id="summary">Coverage and signed area</h2><div class="panel"><dl>'+summary+'</dl><p>Partial area excludes gaps; full area is unknown unless every interval is covered.</p></div></section><section aria-labelledby="chart"><h2 id="chart">Observed segments</h2><div class="panel">'+plot(r)+'<p>Shaded intervals with dashed outlines are gaps; exact coordinate values are below. Chart coordinates are quantized for display and can visually coincide.</p></div></section><section aria-labelledby="nodes"><h2 id="nodes">Exact nodes</h2><div class="grid">'+points+'</div></section><footer><h2>Content integrity</h2><p class="digest">sha256:'+digest+'</p><p>Digest identifies content, not authenticity. Actual browser and print rendering unverified.</p></footer></main></body></html>\n'
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound');sys.stdout.buffer.write(render(json.loads(s,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
