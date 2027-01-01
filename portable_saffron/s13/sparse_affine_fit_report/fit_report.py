"""Passive descriptive paired-data report; no line extrapolation or imputation."""
import hashlib,html,json,sys
from pathlib import Path
from fractions import Fraction as F
from fit_coverage import audit
from affine_fit import need,unique
PINS={'affine_fit.py':'291b144acef20893735d80d93bff21f99bd774dbda2672e76f265d1fb0a7bfef','fit_coverage.py':'c4d286768504ffe32c8f7e55ddb9b00aa8aca1f0047e305abcffdd562b9ba159'}
for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
def esc(v):return html.escape('—' if v is None else str(v))
def q(v):
 n=(v*1000).numerator//(v*1000).denominator;return f'{n//1000}.{n%1000:03}'
def plot(r):
 pts=[(v['index'],v['role'],F(v['x']['exact']),F(v['y']['exact'])) for v in r['rows'] if v['complete']]
 s=['<svg viewBox="0 0 640 360" width="640" height="360" role="img" aria-labelledby="plot-title plot-desc"><title id="plot-title">Observed paired values</title><desc id="plot-desc">Fit rows are circles, check rows squares. Line is limited to observed fit x domain. Axes independently scaled; exact text authoritative.</desc><rect x="30" y="30" width="580" height="300" fill="#f4f7fa" stroke="#65778b"/>']
 if not pts:s.append('<text x="320" y="180" text-anchor="middle" fill="#34455b">No complete pairs</text>')
 else:
  xs=[x for i,role,x,y in pts];ys=[y for i,role,x,y in pts];endpoints=[]
  if r['fit']:
   a=[x for i,role,x,y in pts if role=='fit'];m=F(r['fit']['slope']);b=F(r['fit']['intercept']);endpoints=[(x,m*x+b) for x in (min(a),max(a))]
   ys.extend(y for x,y in endpoints)
  xmin,xmax=min(xs),max(xs);ymin,ymax=min(ys),max(ys)
  X=lambda x:F(40)+F(560)*(x-xmin)/(xmax-xmin) if xmax!=xmin else F(320)
  Y=lambda y:F(40)+F(280)*(ymax-y)/(ymax-ymin) if ymax!=ymin else F(180)
  if endpoints:
   (x1,y1),(x2,y2)=endpoints;s.append(f'<line data-fit-line="true" x1="{q(X(x1))}" y1="{q(Y(y1))}" x2="{q(X(x2))}" y2="{q(Y(y2))}" stroke="#126654" stroke-width="3"/>')
  for i,role,x,y in pts:
   if role=='fit':s.append(f'<circle data-observation="{i}" data-role="fit" cx="{q(X(x))}" cy="{q(Y(y))}" r="4" fill="#17263a" stroke="#ffffff"/>')
   else:s.append(f'<rect data-observation="{i}" data-role="check" x="{q(X(x)-4)}" y="{q(Y(y)-4)}" width="8" height="8" fill="#8a3218" stroke="#ffffff"/>')
 s.append('</svg>');return ''.join(s)
def render(d):
 r=audit(d);f=r['fit'] or {};byindex={v['index']:v for v in f.get('rows',[])};digest=hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()
 def term(k,v):return '<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>'
 summary=''.join(term(k,v) for k,v in [('Status',r['status']),('Reason',r['reason']),('Fit pairs',r['coverage']['fit']['pair_fraction']),('Check pairs',r['coverage']['check']['pair_fraction']),('Exact slope',f.get('slope')),('Exact intercept',f.get('intercept')),('Fit SSE',f.get('fit_sse')),('Tolerance',r['tolerance']),('Check within tolerance',f.get('check_within_tolerance'))])
 cards=[]
 for p in r['rows']:
  v=byindex.get(p['index'],{});fields=[('Role',p['role']),('x state',p['x']['state']),('x exact',p['x'].get('exact')),('y state',p['y']['state']),('y exact',p['y'].get('exact')),('Fitted',v.get('fitted')),('Residual',v.get('residual')),('Within exact tolerance',v.get('within_tolerance')),('Outside fit range',v.get('outside_fit_range'))]
  cards.append('<article class="card"><h3>Pair '+str(p['index'])+'</h3><dl>'+''.join(term(k,val) for k,val in fields)+'</dl></article>')
 style="""*{box-sizing:border-box}body{margin:0;background:#eaf0f5;color:#17263a;font:1rem/1.5 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:clamp(1rem,4vw,3rem)}header{background:#17263a;color:#fff;border-radius:1rem;padding:1.5rem}h1{font-size:clamp(1.6rem,4vw,2.6rem);line-height:1.2}.panel,.card{background:#fff;border:1px solid #8999a8;border-radius:.8rem;padding:1rem;min-width:0}.grid,.panel dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:1rem}dt{font-weight:700;color:#34455b}dd{margin:0;overflow-wrap:anywhere}h3{color:#126654}svg{display:block;width:100%;max-width:640px;height:auto;margin:auto}.digest{overflow-wrap:anywhere;font-family:monospace}footer{margin-top:2rem;border-top:1px solid #8999a8}@media print{body{background:white}header{background:white;color:#17263a;border:1px solid #8999a8}.card{break-inside:avoid}}"""
 return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Descriptive paired fit evidence</title><style>'+style+'</style></head><body><main><header><p>POCKET / SAFFRON • SYNTHETIC DATA</p><h1>Descriptive paired fit evidence</h1><p>No imputation. No prediction or physical authority.</p></header><section aria-labelledby="summary"><h2 id="summary">Fit and coverage</h2><div class="panel"><dl>'+summary+'</dl></div></section><section aria-labelledby="chart"><h2 id="chart">Observed pairs and fitted line</h2><div class="panel">'+plot(r)+'<p>Circles: fit rows. Squares: check rows. Line restricted to observed fit x domain; axes independently scaled. Plot quantized to 0.001 SVG unit; exact text authoritative.</p></div></section><section aria-labelledby="pairs"><h2 id="pairs">Exact pair evidence</h2><div class="grid">'+''.join(cards)+'</div></section><footer><h2>Content integrity</h2><p class="digest">sha256:'+digest+'</p><p>Digest identifies content only. Browser, mobile, physical print and installed host unverified.</p></footer></main></body></html>\n'
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input limit');sys.stdout.buffer.write(render(json.loads(raw,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
