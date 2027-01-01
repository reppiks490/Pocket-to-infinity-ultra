"""Passive ordinary equality coverage grid, exact source and derived evidence."""
import hashlib,html,json,sys
from pathlib import Path
from system_coverage import audit
from linear_system import need,unique
PINS={'linear_system.py':'be85cd349a0cadad6368a4c11a7d2692b7efceab3730e63847cd3cdf50ec77a5','system_coverage.py':'ac3ea314e03e508aa2108a033b9fee044c843a0b1da91936a391eea979966c06'}
for p,h in PINS.items():need(hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()==h,'dependency mismatch')
def esc(v):return html.escape('—' if v is None else str(v))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
TOKENS={'observed':('V','#126654','#ffffff'),'zero':('0','#34455b','#ffffff'),'absent':('A','#eaf0f5','#17263a'),'null':('N','#8a3218','#ffffff'),'blank':('B','#f4f7fa','#17263a'),'invalid':('I','#8a3218','#ffffff')}
def grid(a):
 n=a['columns'];m=len(a['rows']);w=48+40*(n+1);h=44+40*m
 out=[f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="grid-title grid-desc"><title id="grid-title">Declared coefficient and RHS coverage</title><desc id="grid-desc">Each cell is marked with a literal state code. Zero is observed, not missing. All positions retained.</desc>']
 for j in range(n+1):out.append(f'<text x="{46+40*j}" y="19" fill="#17263a" font-size="12" text-anchor="middle">{j if j<n else "RHS"}</text>')
 for i,row in enumerate(a['rows']):
  out.append(f'<text x="12" y="{47+40*i}" fill="#17263a" font-size="12" text-anchor="middle">{i}</text>')
  for j,v in enumerate(row['cells']+[row['rhs']]):
   state='zero' if v['state']=='observed' and v['exact']=='0' else v['state'];letter,bg,fg=TOKENS[state];x=27+40*j;y=27+40*i
   out.append(f'<rect data-cell="{i}:{j}" data-state="{state}" x="{x}" y="{y}" width="38" height="38" rx="4" fill="{bg}" stroke="#65778b"/><text x="{x+19}" y="{y+24}" text-anchor="middle" fill="{fg}" font-size="15">{letter}</text>')
 out.append('</svg>');return ''.join(out)
def render(d):
 a=audit(d);o=a['observed'] or {};digest=hashlib.sha256(canon(a).encode()).hexdigest()
 def term(k,v):return '<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>'
 summary=''.join(term(k,v) for k,v in [('Full status',a['full_status']),('Complete equations',a['coverage']['complete_fraction']),('Observed coefficients',str(a['coverage']['observed_coefficients'])+' / '+str(a['coverage']['declared_coefficients'])),('Complete original indices',canon(a['complete_indices'])),('Observed subset status',o.get('status')),('Observed rank',o.get('rank'))])
 cards=[]
 for r in a['rows']:
  fields=[]
  for j,v in enumerate(r['cells']+[r['rhs']]):
   label='Coefficient '+str(j) if j<a['columns'] else 'RHS';fields.append(term(label+' state',v['state'])+term(label+' exact',v.get('exact'))+term(label+' raw',canon(v['raw']) if 'raw'in v else None))
  cards.append('<article class="card"><h3>Equation '+str(r['index'])+'</h3><dl>'+''.join(fields)+'</dl></article>')
 derived=term('Status','No complete equations') if not o else ''.join(term(k,canon(o.get(v))) for k,v in [('Exact particular','particular'),('Nullspace basis','nullspace'),('Exact residual','residual'),('Reduced system','reduced'),('Row transform','row_transform'),('Contradiction witness','contradiction')])
 explanation='<p>Observed equation combination establishes 0 = 1. Witness weights follow complete original indices above.</p>' if o.get('contradiction') else ''
 style="""*{box-sizing:border-box}body{margin:0;background:#eaf0f5;color:#17263a;font:1rem/1.5 system-ui,sans-serif}main{max-width:72rem;margin:auto;padding:clamp(1rem,4vw,3rem)}header{background:#17263a;color:#fff;border-radius:1rem;padding:1.5rem}h1{font-size:clamp(1.6rem,4vw,2.6rem);line-height:1.2}.panel,.card{background:#fff;border:1px solid #8999a8;border-radius:.8rem;padding:1rem;min-width:0}.grid,.panel dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:1rem}dt{font-weight:700;color:#34455b}dd{margin:0;overflow-wrap:anywhere}h3{color:#126654}svg{display:block;width:100%;max-width:640px;height:auto;margin:auto}.digest{overflow-wrap:anywhere;font-family:monospace}footer{margin-top:2rem;border-top:1px solid #8999a8}@media print{body{background:white}header{background:white;color:#17263a;border:1px solid #8999a8}.card{break-inside:avoid}}"""
 return '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact equality coverage</title><style>'+style+'</style></head><body><main><header><p>POCKET / SAFFRON • SYNTHETIC DATA</p><h1>Exact equality coverage</h1><p>No inferred zero. Abstract ordinary mathematics only.</p></header><section aria-labelledby="summary"><h2 id="summary">Coverage and consistency</h2><div class="panel"><dl>'+summary+'</dl></div></section><section aria-labelledby="chart"><h2 id="chart">Declared matrix coverage</h2><div class="panel">'+grid(a)+'<p>V: observed nonzero; 0: observed zero; A: absent; N: null; B: blank; I: invalid. Exact text follows.</p></div></section><section aria-labelledby="source"><h2 id="source">Source equations</h2><div class="grid">'+''.join(cards)+'</div></section><section aria-labelledby="derived"><h2 id="derived">Observed subset algebra</h2><div class="panel"><dl>'+derived+'</dl>'+explanation+'<p>A complete-subset solution is not proof of full-system consistency when incomplete.</p></div></section><footer><h2>Content integrity</h2><p class="digest">sha256:'+digest+'</p><p>Digest identifies content only. Actual browser, mobile, physical print and installed host unverified.</p></footer></main></body></html>\n'
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input limit');sys.stdout.buffer.write(render(json.loads(raw,object_pairs_hook=unique)).encode())
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
