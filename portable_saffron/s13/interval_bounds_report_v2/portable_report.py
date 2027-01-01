"""Passive exact abstract interval arithmetic summary."""
import html,json,sys
from portable_csv import export,read_rows
def esc(x):return html.escape(str(x),quote=True)
def label(x):return "—" if x is None else esc(x)
def render(obj):
 rows=read_rows(export(obj));m={x["id"]:x["detail"] for x in rows if x["kind"]=="summary"};data=[x for x in rows if x["kind"]=="record"]
 h=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact interval arithmetic v2</title><style>body{margin:0 auto;max-width:76rem;padding:1rem;background:#fff;color:#17263a;font:16px system-ui,sans-serif;overflow-wrap:anywhere}.cards{display:flex;flex-wrap:wrap;gap:.75rem}.card{border:1px solid #506275;padding:.75rem;min-width:10rem;background:#f2f6fa}.scroll{overflow:auto;border:1px solid #506275}.scroll:focus-visible{outline:3px solid #164c99;outline-offset:2px}table{border-collapse:collapse;width:100%;min-width:64rem}th,td{text-align:left;vertical-align:top;padding:.55rem;border:1px solid #9aa6b4}th{background:#17263a;color:#fff}td{max-width:20rem;overflow-wrap:anywhere}.badge{display:inline-block;color:white;padding:.2rem .4rem;font-weight:600}.bounded{background:#146044}.undefined_possible_zero{background:#8b2938}.incomplete{background:#4b5563}</style></head><body><main><h1>Exact interval arithmetic v2</h1><p>Independent set membership: the operands may vary independently inside their supplied closed bounds. This is not a confidence interval or model of correlated values. Undefined means a denominator can include zero; no finite bound is invented.</p><h2>Coverage</h2><div class="cards">']
 for k,t in [("schema_version","Schema version"),("declared","Declared"),("both_observed","Both operands observed"),("bounded","Bounded results"),("undefined","Undefined possible zero"),("incomplete","Incomplete"),("both_observed_coverage","Input coverage"),("bounded_fraction_of_observed","Bounded among observed"),("places","Decimal places")]:
  h.append(f'<div class="card"><strong>{t}</strong><br>{label(m[k])}</div>')
 h.append('</div><h2>Exact record detail</h2><div class="scroll" tabindex="0" role="region" aria-label="Scrollable interval table"><table><thead><tr>')
 for t in ("ID","Operation","Left (state/raw)","Right (state/raw)","Status","Exact lower","Exact upper","Outer lower","Outer upper","Inner lower","Inner upper","Exact grid points","Safe number projection","Exact detail"):h.append(f'<th scope="col">{t}</th>')
 h.append('</tr></thead><tbody>')
 for x in data:
  h.append(f'<tr><td>{label(x["id"])}</td><td>{label(x["operation"])}</td>')
  for side in ("left","right"):
   st=x[side+"_state"];raw="—" if st=="absent" else x[side+"_raw_json"]
   h.append(f'<td>{esc(st)}<br>{esc(raw)}</td>')
  st=x["status"];h.append(f'<td><span class="badge {esc(st)}">{esc(st)}</span></td>')
  for k in ("exact_lower","exact_upper","outer_lower","outer_upper","inner_lower","inner_upper","grid_points_exact","grid_points_safe","detail"):
   val=x[k];
   if k=="grid_points_safe" and val is None and x["grid_points_exact"] is not None:val="Too large for safe number"
   h.append(f'<td>{label(json.dumps(val,sort_keys=True,ensure_ascii=True) if isinstance(val,dict) else val)}</td>')
  h.append('</tr>')
 h.append('</tbody></table></div><p>Outer is the smallest enclosing decimal grid interval; inner shows the extreme grid points actually inside the exact range. — means unavailable or not applicable. Grid count zero means no representable point inside, not missing data. Exact grid count is authoritative decimal text; the optional numeric projection is not available when too large. Raw JSON text is not reparsed.</p></main></body></html>')
 return ''.join(h)+'\n'
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError("input too long")
  sys.stdout.write(render(json.loads(b)))
 except (ValueError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);sys.exit(2)
