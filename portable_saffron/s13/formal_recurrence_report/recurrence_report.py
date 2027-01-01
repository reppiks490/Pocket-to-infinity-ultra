"""Passive finite formal recurrence report."""
import sys,json
from html import escape
from recurrence import load
from sparse_recurrence import sparse
def e(v):return escape("Unavailable" if v is None else str(v),quote=True)
def table(title,cols,rows):
    return [f'<section><h2>{e(title)}</h2><table><caption>{e(title)}</caption><thead><tr>'+''.join(f'<th scope="col">{e(k)}</th>' for k in cols)+'</tr></thead><tbody>',*['<tr>'+''.join(f'<td>{e(v)}</td>' for v in r)+'</tr>' for r in rows],'</tbody></table></section>']
def report(d):
    r=sparse(d)
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact formal recurrence</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.known{color:#0d603e}.unavailable{color:#70411b}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact formal recurrence</h1><p>Finite formal sequence, not time or prediction. Missing seeds remain independent symbols; known constant is not an imputed value.</p><section><h2>Coverage</h2><dl>']
    for k,v in [('Order',r['order']),('Declared terms',r['terms']),('Exact terms',r['exact_terms']),('Undetermined terms',r['terms']-r['exact_terms'])]:
        out.append(f'<div><dt>{e(k)}</dt><dd class="{"known" if k=="Exact terms" else "unavailable" if k=="Undetermined terms" else "known"}">{e(v)}</dd></div>')
    out+=['</dl></section>']
    out+=table('Seed observations',['Index','State','Raw seed (JSON)','Exact'],[(x['index'],x['state'],json.dumps(x['raw'],ensure_ascii=True,allow_nan=False),x['exact']) for x in r['input_records']])
    out+=table('Formal coefficients',['Lag','Coefficient'],[(i+1,x) for i,x in enumerate(r['coefficients'])]+[('Bias',r['bias'])])
    out+=table('Term determinacy',['Index','Exact','Constant projection','Unknown weights','Display'],[(i,f['exact'],f['constant'],', '.join(f['unknown_weights']),d['display'] if d else None) for i,(f,d) in enumerate(zip(r['forms'],r['value_display']))])
    out+=table('Contribution audit',['Term','Lag','Exact','Constant projection','Unknown weights'],[(row['index'],i+1,f['exact'],f['constant'],', '.join(f['unknown_weights'])) for row in r['rows'] for i,f in enumerate(row['contribution_forms'])])
    out+=table('Rounding reconciliation',['Term','Independent displayed sum','Rounded exact','Difference'],[(x['index'],(x['reconciliation'] or {}).get('independent_sum_display'),(x['reconciliation'] or {}).get('rounded_exact_display'),(x['reconciliation'] or {}).get('display_sum_minus_rounded_exact')) for x in r['rows']])
    out+=['<p>Unknown contributions can cancel to an exact term. When any contribution is unavailable, independent display reconciliation remains unavailable. A zero constant projection is not an observed zero. Exact JSON is authoritative.</p></main></html>']
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
