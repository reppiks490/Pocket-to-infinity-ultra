"""Passive abstract table window coverage report."""
import sys,json
from html import escape
from table_window import load
from sparse_table_window import sparse
def e(v):return escape("Unavailable" if v is None else str(v),quote=True)
def table(title,cols,rows):
    return [f'<section><h2>{e(title)}</h2><table><caption>{e(title)}</caption><thead><tr>'+''.join(f'<th scope="col">{e(k)}</th>' for k in cols)+'</tr></thead><tbody>',*['<tr>'+''.join(f'<td>{e(v)}</td>' for v in r)+'</tr>' for r in rows],'</tbody></table></section>']
def report(d):
    r=sparse(d)
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact abstract table window coverage</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.known{color:#0d603e}.unavailable{color:#70411b}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact abstract table window coverage</h1><p>Half-open abstract row/column selections. Overlaps are independent. Observed-only and complete totals are distinct; no imputation.</p><section><h2>Table coverage</h2><dl>']
    for k,v in [('Rows',r['rows']),('Columns',r['columns']),('Observed cells',r['counts']['observed']),('Declared cells',r['rows']*r['columns'])]:
        out.append(f'<div><dt>{e(k)}</dt><dd class="known">{e(v)}</dd></div>')
    out+=['</dl></section>']
    out+=table('Window coverage',['Window index','Selection','Observed cells','Declared cells','Exact coverage','Complete'],[(x['index'],x['window'],x['observed_cells'],x['cells'],x['coverage'],x['complete']) for x in r['windows']])
    out+=table('Window aggregates',['Window','Observed-only total','Observed-only mean','Full total','Full mean'],[(x['index'],x['known_total'],x['known_mean'],x['total'],x['mean']) for x in r['windows']])
    out+=table('Observed rounding audit',['Window','Independent displayed sum','Rounded exact subtotal','Difference'],[(x['index'],(x['known_reconciliation'] or {}).get('independent_sum_display'),(x['known_reconciliation'] or {}).get('rounded_exact_display'),(x['known_reconciliation'] or {}).get('display_sum_minus_rounded_exact')) for x in r['windows']])
    out+=table('Window states',['Window','Absent','Null','Blank','Invalid','Observed'],[(x['index'],*[x['counts'][k] for k in ('absent','null','blank','invalid','observed')]) for x in r['windows']])
    out+=table('Cell observations',['Row','Column','State','Raw (JSON)','Exact'],[(x['row'],x['column'],x['state'],json.dumps(x['raw'],ensure_ascii=True,allow_nan=False),x['exact']) for x in r['input_records']])
    out+=['<p class="unavailable">Unavailable is not zero. The observed denominator is never the full window when missing cells exist; full totals require complete coverage. No physical, geographic, time, predictive or financial interpretation.</p></main></html>']
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
