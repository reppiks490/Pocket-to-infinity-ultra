"""Passive HTML report for ordinary rational approximation."""
import html,json,sys
from rational_csv import export, read_rows
def esc(x):return html.escape(str(x),quote=True)
def label(x):return "—" if x is None else esc(x)
def render(obj):
 rows=read_rows(export(obj));m={r["id_or_metric"]:r["metric_json"] for r in rows if r["kind"]=="summary"}
 data=[r for r in rows if r["kind"]=="record"]
 h=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact rational approximation</title><style>body{margin:0 auto;max-width:76rem;padding:1rem;background:#fff;color:#17263a;font:16px system-ui,sans-serif;overflow-wrap:anywhere}h1,h2{line-height:1.2}section{margin-block:1rem}.cards{display:flex;flex-wrap:wrap;gap:.75rem}.card{border:1px solid #506275;padding:.75rem;min-width:10rem;background:#f2f6fa}.scroll{overflow:auto;border:1px solid #506275}.scroll:focus-visible{outline:3px solid #164c99;outline-offset:2px}table{border-collapse:collapse;width:100%;min-width:52rem}th,td{text-align:left;vertical-align:top;padding:.55rem;border:1px solid #9aa6b4}th{background:#17263a;color:#fff}td{max-width:20rem;overflow-wrap:anywhere}.badge{display:inline-block;color:white;padding:.2rem .4rem;font-weight:600}.feasible{background:#146044}.infeasible{background:#8b2938}.absent{background:#4b5563}.null{background:#4c467a}.blank{background:#6a471c}.invalid{background:#62466a}</style></head><body><main><h1>Exact rational approximation</h1>']
 h.append('<p>Ordinary number representation; not measurement uncertainty. Nearest error = nearest − exact. Brackets enclose the exact value; a tolerance candidate uses the smallest eligible denominator.</p>')
 h.append('<section aria-labelledby="summary"><h2 id="summary">Summary</h2><div class="cards">')
 for key,title in [('declared','Declared'),('observed','Observed'),('coverage','Observed coverage'),('feasible','Tolerance feasible'),('infeasible','Tolerance infeasible'),('observed_fraction_feasible','Feasible fraction of observed'),('max_denominator','Maximum denominator'),('declared_tolerance','Absolute tolerance')]:
  h.append(f'<div class="card"><strong>{title}</strong><br>{label(m[key])}</div>')
 h.append('</div></section><section aria-labelledby="records"><h2 id="records">Record detail</h2><div class="scroll" tabindex="0" role="region" aria-label="Scrollable exact rational table"><table><thead><tr>')
 for title in ("ID","State","Raw JSON","Exact","Nearest","Lower","Upper","Nearest error","Width","Tolerance candidate","Denominator","Tolerance error"):h.append(f'<th scope="col">{title}</th>')
 h.append('</tr></thead><tbody>')
 for r in data:
  state=r["status"] if r["state"]=="observed" else r["state"]
  raw="—" if r["state"]=="absent" else json.dumps(r["raw_json"],ensure_ascii=True,sort_keys=True)
  h.append(f'<tr><td>{label(r["id_or_metric"])}</td><td><span class="badge {esc(state)}">{esc(state)}</span></td><td>{esc(raw)}</td>')
  for k in ("exact","nearest","lower","upper","error","width","candidate","denominator","tolerance_error"):
   h.append(f'<td>{label(r[k])}</td>')
  h.append('</tr>')
 h.append('</tbody></table></div></section><p>— means unavailable or not applicable, not zero. Infeasible records remain observed; no imputation.</p></main></body></html>')
 return ''.join(h)+'\n'
if __name__=="__main__":
 try:
  raw=sys.stdin.buffer.read(65537)
  if len(raw)>65536:raise ValueError("input too large")
  sys.stdout.write(render(json.loads(raw)))
 except (ValueError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);sys.exit(2)
