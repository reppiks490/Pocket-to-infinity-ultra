"""Passive abstract finite compatibility audit report."""
import sys,json
from html import escape
from finite_period import load
from sparse_finite_period import sparse
def e(v):return escape("Unavailable" if v is None else str(v),quote=True)
def table(title,cols,rows):
    return [f'<section><h2>{e(title)}</h2><table><caption>{e(title)}</caption><thead><tr>'+''.join(f'<th scope="col">{e(k)}</th>' for k in cols)+'</tr></thead><tbody>',*['<tr>'+''.join(f'<td>{e(v)}</td>' for v in r)+'</tr>' for r in rows],'</tbody></table></section>']
def report(d):
    r=sparse(d)
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact finite compatibility audit</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.known{color:#0d603e}.unavailable{color:#70411b}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact finite compatibility audit</h1><p>Each candidate is checked against finite observed equality constraints. Conflicting residue witnesses can disprove a candidate even when direct pairs are unavailable.</p><section><h2>Observation coverage</h2><dl>']
    for k,v in [('Positions',r['positions']),('Observed',r['observed_count']),('Exact coverage',r['coverage']),('Complete',r['complete'])]:
        out.append(f'<div><dt>{e(k)}</dt><dd class="known">{e(v)}</dd></div>')
    out+=['</dl></section>']
    out+=table('Finite tested candidates',['Candidate','Status','Known direct pairs','Declared direct pairs','Conflicting residues','Whole repeats'],[(c['period'],c['status'],c['known_direct_pairs'],c['declared_direct_pairs'],len(c['conflicting_residues']),c['whole_repeats']) for c in r['candidates']])
    out+=table('Observed contradiction witnesses',['Candidate','Residue','First position','Conflicting position'],[(c['period'],w['residue'],w['first'],w['conflict']) for c in r['candidates'] for w in c['witnesses']])
    out+=table('Position states',['State','Count'],[(k,v) for k,v in r['counts'].items()])
    out+=table('Position observations',['Index','Present','State','Raw (JSON)','Exact value'],[(x['index'],x['present'],x['state'],json.dumps(x['raw'],ensure_ascii=True,allow_nan=False),x['value']) for x in r['records']])
    out+=['<p class="unavailable">Incomplete compatibility does not verify an offset. Unknown values are not filled. No extrapolation, signal, time, physical, prediction or financial interpretation.</p></main></html>']
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
