"""Passive descriptive matched-pair rank report."""
import sys,json
from html import escape
from rank_agreement import load
from sparse_rank_agreement import sparse
def e(v):return escape("Unavailable" if v is None else str(v),quote=True)
def table(title,cols,rows):
    return [f'<section><h2>{e(title)}</h2><table><caption>{e(title)}</caption><thead><tr>'+''.join(f'<th scope="col">{e(k)}</th>' for k in cols)+'</tr></thead><tbody>',*['<tr>'+''.join(f'<td>{e(v)}</td>' for v in r)+'</tr>' for r in rows],'</tbody></table></section>']
def report(d):
    r=sparse(d)
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Descriptive paired midrank agreement</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.8rem}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.known{color:#0d603e}.unavailable{color:#70411b}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Descriptive paired midrank agreement</h1><p>Rank agreement among complete supplied pairs only. Ties use average rank; no inference, prediction or full-data estimate from missing pairs.</p><section><h2>Pair coverage</h2><dl>']
    v=r['agreement_display'] or {}
    for k,z in [('Declared pairs',r['declared_pairs']),('Complete pairs',r['complete_pairs']),('Exact coverage',r['coverage']),('Subset status',r['status']),('Subset signed coefficient',v.get('nearest')),('Subset outward lower',v.get('outward_lower')),('Subset outward upper',v.get('outward_upper')),('Subset squared magnitude',r['squared_agreement']),('Subset sign',r['sign']),('Full squared magnitude',r['full_squared_agreement']),('Full sign',r['full_sign'])]:
        out.append(f'<div><dt>{e(k)}</dt><dd class="{"unavailable" if z is None else "known"}">{e(z)}</dd></div>')
    out+=['</dl></section>']
    out+=table('Field coverage',['Field','Absent','Null','Blank','Invalid','Observed'],[(k,*[r[k+'_counts'][s] for s in ('absent','null','blank','invalid','observed')]) for k in ('x','y')])
    out+=table('Paired observations',['Index','X state','X raw (JSON)','Y state','Y raw (JSON)','Matched'],[(x['index'],x['x']['state'],json.dumps(x['x']['raw'],ensure_ascii=True,allow_nan=False),x['y']['state'],json.dumps(x['y']['raw'],ensure_ascii=True,allow_nan=False),x['complete']) for x in r['input_records']])
    out+=table('Complete-pair ranks',['Source index','Exact x','Exact y','Rank x','Rank y','Centered product'],[(x['source_index'],x['x'],x['y'],x['rank_x'],x['rank_y'],x['centered_product']) for x in r['rows']])
    out+=['<p class="unavailable">Undefined agreement is not zero. Squared magnitude is not the signed coefficient. No p-values, inference, prediction, time, physical or financial interpretation. Exact JSON is authoritative.</p></main></html>']
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    try:sys.stdout.write(report(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
