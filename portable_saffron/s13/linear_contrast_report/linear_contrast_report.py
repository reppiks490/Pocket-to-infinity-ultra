"""Passive supplied signed contrast report."""
import sys,json
from html import escape
from linear_contrast import load
from sparse_linear_contrast import sparse
def e(v):return escape("Unavailable" if v is None else str(v),quote=True)
def table(title,cols,rows):
    return [f'<section><h2>{e(title)}</h2><table><caption>{e(title)}</caption><thead><tr>'+''.join(f'<th scope="col">{e(k)}</th>' for k in cols)+'</tr></thead><tbody>',*['<tr>'+''.join(f'<td>{e(v)}</td>' for v in r)+'</tr>' for r in rows],'</tbody></table></section>']
def report(d):
    r=sparse(d)
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact abstract signed contrasts</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.known{color:#0d603e}.unavailable{color:#70411b}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact abstract signed contrasts</h1><p>Supplied signed weights and row values. A missing value with zero weight gives an exact zero contribution, not an observation. Known subtotal and full total are distinct.</p><section><h2>Input coverage</h2><dl>']
    for k,v in [('Rows',len(r['rows'])),('Contrasts',len(r['contrasts'])),('Observed rows',r['counts']['observed']),('Absent rows',r['counts']['absent'])]:
        out.append(f'<div><dt>{e(k)}</dt><dd class="known">{e(v)}</dd></div>')
    out+=['</dl></section>']
    out+=table('Contrast coverage',['Contrast','Known terms','Unknown terms','Observed nonzero weight','Zero weight','Full determined'],[(c['id'],c['determined_contributions'],c['undetermined_contributions'],c['observed_nonzero_weight'],c['zero_weight_count'],c['complete']) for c in r['contrasts']])
    out+=table('Exact aggregates',['Contrast','Known subtotal','Full total','Positive','Negative','Cancellation fraction'],[(c['id'],c['known_total'],c['total'],c['positive'],c['negative'],c['cancellation_fraction']) for c in r['contrasts']])
    out+=table('Rounding audit',['Contrast','Known displayed sum','Rounded known subtotal','Difference','Full difference'],[(c['id'],(c['known_reconciliation'] or {}).get('independent_sum_display'),(c['known_reconciliation'] or {}).get('rounded_exact_display'),(c['known_reconciliation'] or {}).get('display_sum_minus_rounded_exact'),(c['reconciliation'] or {}).get('display_sum_minus_rounded_exact')) for c in r['contrasts']])
    out+=table('Contributions',['Contrast','Row','Weight','State','Exact contribution','Display'],[(c['id'],x['id'],c['weights'][i],c['contribution_states'][i],c['contributions'][i],(c['contribution_display'][i] or {}).get('display')) for c in r['contrasts'] for i,x in enumerate(r['rows'])])
    out+=table('Input observations',['Row','Present','State','Raw (JSON)','Exact'],[(x['id'],x['present'],x['state'],json.dumps(x['raw'],ensure_ascii=True,allow_nan=False),x['value']) for x in r['rows']])
    out+=['<p class="unavailable">Unavailable is not zero. Zero-weight terms are structurally determined even if the row value is absent. No physical, time, predictive, people scoring or financial interpretation.</p></main></html>']
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
