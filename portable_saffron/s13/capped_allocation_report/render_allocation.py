"""Passive HTML for ordinary synthetic allocation and observation coverage."""
import hashlib,html,json,sys
from pathlib import Path
PINS={'allocation_csv.py':'7f330a6d9f55d86fcadd44fd74b9169b1182eaf8a07ea25b681328a9c1ec6b5b','allocation_observation.py':'18c1627861f9c74764b8d6952c026886a913f4b82e2b92aaf4415b0f02513d74','capped_allocate.py':'daae3dcd71f6332344c65cb7593d4fabbf8056822310ad14b85bd826b6bcae42'}
for name,h in PINS.items():
 if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
from allocation_observation import audit
from allocation_csv import canonical
from capped_allocate import unique,need
def esc(v):return html.escape('—' if v is None else str(v))
def metric(k,v):return '<div class="metric"><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>'
def bar(n,cap,klass):
 if n is None:return '<span class="missing">Not observed</span>'
 # Exact integer basis points, floor; nonzero values smaller than 1 bp are text-visible.
 bp=n*10000//cap if cap else 0
 return '<div class="track" aria-hidden="true"><span class="'+klass+'" style="width:'+str(bp//100)+'.'+str(bp%100).zfill(2)+'%" data-bp="'+str(bp)+'"></span></div>'
def render(a):
 r=audit(a);s=r['summary'];p=r['plan'];hash=hashlib.sha256(canonical(r).encode()).hexdigest()
 cards=[]
 for plan,o in zip(p['rows'],r['rows']):
  observed=o['observed_delivered'];cap=plan['maximum'];raw=o.get('observation')
  text='Absent' if raw is None else 'Missing field' if 'delivered' not in raw else canonical(raw['delivered'])
  cards.append('<article class="card" data-state="'+esc(o['state'])+'"><h3>'+esc(o['id'])+'</h3><p class="state">'+esc(o['state'])+'</p><dl>'+metric('Allocated / capacity',f"{plan['allocated']} / {cap}")+metric('Exact ideal',plan['ideal_exact'])+metric('Reported value',text)+metric('Observed delivery',observed)+metric('Shortfall',o['shortfall'])+metric('Surplus',o['surplus'])+'</dl><p class="barlabel">Allocated '+esc(plan['allocated'])+' of '+esc(cap)+'</p>'+bar(plan['allocated'],cap,'plan')+'<p class="barlabel">Observed '+esc(observed)+' of '+esc(cap)+'</p>'+bar(observed,cap,'actual')+'</article>')
 metrics=[('Allocated units',p['allocated_total']),('Observed rows',f"{s['observed_count']} / {s['declared_count']}"),('Observed planned coverage',s['plan_unit_coverage']),('Known delivered',s['known_delivered']),('Known row shortfall',s['known_shortfall']),('Known row surplus',s['known_surplus']),('Conditional shortfall range',f"{s['shortfall_min']}–{s['shortfall_max']}")]
 style="""*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#eaf0f5;color:#17263a;font:1rem/1.5 system-ui,sans-serif}main{max-width:75rem;margin:auto;padding:clamp(1rem,4vw,3rem)}header{background:#17263a;color:white;padding:1.5rem;border-radius:1rem}h1{font-size:clamp(1.6rem,4vw,2.6rem);line-height:1.2;margin:.2em 0}h2{font-size:1.4rem}.summary,.card{background:#fff;border:1px solid #8999a8;border-radius:.8rem;padding:1rem;min-width:0}.summary dl,.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:1rem}dl{margin:0}dt{font-weight:700;color:#34455b}dd{margin:0;overflow-wrap:anywhere}.metric{min-width:0;margin-bottom:.4rem}.state,h3{color:#124b60;font-weight:700}.track{background:#dce6ed;height:.75rem;border:1px solid #536a7d;border-radius:.25rem;overflow:hidden}.track span{display:block;height:100%}.plan{background:#245a80}.actual{background:#08735c}.missing,.barlabel{font-size:.9rem}.digest{overflow-wrap:anywhere;font-family:monospace}footer{margin-top:2rem;border-top:1px solid #8999a8;padding-top:1rem}@media print{body{background:white}header{background:white;color:#17263a;border:1px solid #8999a8}.card{break-inside:avoid}}"""
 return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Synthetic allocation audit</title><style>'+style+'</style></head><body><main><header><p>POCKET / SAFFRON • ORDINARY DATA</p><h1>Allocation and delivery audit</h1><p>Synthetic reference only. Reserved minimums, capped weighted allocation and observed delivery.</p></header><section aria-labelledby="summary"><h2 id="summary">Reconciliation</h2><div class="summary"><dl>'+''.join(metric(k,v) for k,v in metrics)+'</dl><p>Unobserved delivery is not assumed zero. The conditional range assumes delivery between zero and the declared maximum. Surplus in one row does not erase shortfall in another.</p></div></section><section aria-labelledby="items"><h2 id="items">Declared rows</h2><div class="cards">'+(''.join(cards) if cards else '<p>No declared rows</p>')+'</div></section><footer><h2>Content integrity</h2><p class="digest">sha256:'+hash+'</p><p>Digest identifies report content, not authenticity. No actual inventory, native browser, print, host or deployment validation.</p></footer></main></body></html>\n'
if __name__=='__main__':
 try:
  s=sys.stdin.read(500001);need(len(s)<=500000,'input bound')
  sys.stdout.buffer.write(render(json.loads(s,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
