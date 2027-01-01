"""Passive exact sparse path evidence; equal aspect, never bridge missing points."""
import hashlib,html,json,sys
from pathlib import Path
from fractions import Fraction as F
from path_coverage import audit
from length_bounds import need,unique
PINS={'length_bounds.py':'c13667eca1fe83e6a1d875f73a9b9e7eee73fc9cfbb5a18764e652359964a58a','path_coverage.py':'c03313d6abc38c223ae324ec0de1c844ac77542fa2e7ecc5274ac1465736a6b6'}
for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
def esc(v):return html.escape('—' if v is None else str(v))
def q(v):
 n=(v*1000).numerator//(v*1000).denominator;return f'{n//1000}.{n%1000:03}'
def plot(r):
 pts={i:(F(p['x']['exact']),F(p['y']['exact'])) for i,p in enumerate(r['points']) if all(p[a]['state']=='observed' for a in ('x','y'))}
 s=['<svg viewBox="0 0 640 360" width="640" height="360" role="img" aria-labelledby="plot-title plot-desc"><title id="plot-title">Path coordinate plot</title><desc id="plot-desc">Equal horizontal and vertical scale. Lines represent measured adjacent segments only. All complete observed vertices are marked.</desc><rect x="30" y="30" width="580" height="300" fill="#f4f7fa" stroke="#65778b"/>']
 if not pts:s.append('<text x="320" y="180" text-anchor="middle" fill="#34455b">No complete vertices</text>')
 else:
  xmin=min(x for x,y in pts.values());xmax=max(x for x,y in pts.values());ymin=min(y for x,y in pts.values());ymax=max(y for x,y in pts.values())
  dx=xmax-xmin;dy=ymax-ymin;factors=[]
  if dx:factors.append(F(560,dx))
  if dy:factors.append(F(280,dy))
  scale=min(factors) if factors else F(1)
  left=F(320)-scale*dx/2;top=F(180)-scale*dy/2
  def xy(i):
   x,y=pts[i];return q(left+(x-xmin)*scale),q(top+(ymax-y)*scale)
  for e in r['segments']:
   if e['status']=='measured':
    i,j=e['start'],e['end'];a,b=xy(i),xy(j);s.append(f'<line data-segment="{i}:{j}" x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#126654" stroke-width="3"/>')
  for i in pts:
   x,y=xy(i);s.append(f'<circle data-vertex="{i}" cx="{x}" cy="{y}" r="4" fill="#17263a" stroke="#ffffff" stroke-width="1"/>')
 s.append('</svg>');return ''.join(s)
def render(d):
 r=audit(d);digest=hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()
 def term(k,v):return '<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>'
 def interval(x):return x['lower']+' … '+x['upper'] if x else None
 status='Complete path' if r['complete_length'] else 'Incomplete or invalid path'
 summary=''.join(term(k,v) for k,v in [('Status',status),('Known segment length',interval(r['known_length'])),('Complete path length',interval(r['complete_length'])),('Observed coordinates',r['coverage']['coordinates']),('Complete vertices',r['coverage']['vertices']),('Measured segments',r['coverage']['segments']),('Closed requested',r['closed'])])
 vertices=''.join('<article class="card"><h3>Vertex '+str(i)+'</h3><dl>'+''.join(term(a+' state',p[a]['state'])+term(a+' exact',p[a].get('exact'))+term(a+' raw',json.dumps(p[a]['raw'],ensure_ascii=True) if 'raw' in p[a] else None) for a in ('x','y'))+'</dl></article>' for i,p in enumerate(r['points']))
 segments=''.join('<article class="card"><h3>Segment '+str(e['start'])+' → '+str(e['end'])+'</h3><dl>'+term('Status',e['status'])+term('Lower',e.get('lower'))+term('Upper',e.get('upper'))+'</dl></article>' for e in r['segments'])
 style="""*{box-sizing:border-box}body{margin:0;background:#eaf0f5;color:#17263a;font:1rem/1.5 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:clamp(1rem,4vw,3rem)}header{background:#17263a;color:#fff;border-radius:1rem;padding:1.5rem}h1{font-size:clamp(1.6rem,4vw,2.6rem);line-height:1.2}.panel,.card{background:#fff;border:1px solid #8999a8;border-radius:.8rem;padding:1rem;min-width:0}.grid,.panel dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:1rem}dt{font-weight:700;color:#34455b}dd{margin:0;overflow-wrap:anywhere}h3{color:#126654}svg{display:block;width:100%;max-width:640px;height:auto;margin:auto}.digest{overflow-wrap:anywhere;font-family:monospace}footer{margin-top:2rem;border-top:1px solid #8999a8}@media print{body{background:white}header{background:white;color:#17263a;border:1px solid #8999a8}.card{break-inside:avoid}}"""
 return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact path evidence</title><style>'+style+'</style></head><body><main><header><p>POCKET / SAFFRON • SYNTHETIC DESIGN</p><h1>Exact path evidence</h1><p>Abstract planar coordinates; no physical or geographical inference.</p></header><section aria-labelledby="summary"><h2 id="summary">Length and coverage</h2><div class="panel"><dl>'+summary+'</dl><p>Known interval is the measured segment sum, not a full path bound when incomplete.</p></div></section><section aria-labelledby="chart"><h2 id="chart">Equal-scale path plot</h2><div class="panel">'+plot(r)+'<p>Only measured adjacent segments are connected. No gap bridging. Plot quantized to 0.001 SVG unit; exact text authoritative.</p></div></section><section aria-labelledby="vertices"><h2 id="vertices">Vertex evidence</h2><div class="grid">'+vertices+'</div></section><section aria-labelledby="segments"><h2 id="segments">Segment evidence</h2><div class="grid">'+segments+'</div></section><footer><h2>Content integrity</h2><p class="digest">sha256:'+digest+'</p><p>Digest identifies content only. Browser, mobile, physical print and installed host unverified.</p></footer></main></body></html>\n'
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound');sys.stdout.buffer.write(render(json.loads(s,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
