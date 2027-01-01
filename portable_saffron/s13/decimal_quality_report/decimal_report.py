"""Passive exact decimal quality report for supplied ordinary values."""
import sys,json
from html import escape
from decimal_representation import load
from sparse_decimal import sparse
def render(d):
    r=sparse(d)
    def cell(v):
        if v is None:return '<span class="unavailable">Unavailable</span>'
        return escape(str(v))
    def table(caption,headers,rows):
        return '<section><h2>'+escape(caption)+'</h2><table><caption>'+escape(caption)+'</caption><thead><tr>'+''.join('<th scope="col">'+escape(x)+'</th>' for x in headers)+'</tr></thead><tbody>\n'+'\n'.join('<tr>'+''.join('<td>'+cell(v)+'</td>' for v in x)+'</tr>' for x in rows)+'\n</tbody></table></section>'
    head='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Exact decimal display quality</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.unavailable{color:#70411b}.known{color:#0d603e}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Exact decimal display quality</h1><p>Exact rational values are compared with a declared decimal scale, not inferred measurement precision. Unavailable observations stay unavailable.</p>'
    summary=[(k,r[k]) for k in ('positions','places','mode','observed_count','coverage','complete','observed_exact_count','observed_rounded_count','observed_ties','observed_max_abs_error','full_exact_count','full_rounded_count','full_ties','full_max_abs_error')]
    t=[head,table('Coverage and conversion summary',['Field','Value'],summary),table('Observation states',['State','Count'],list(r['counts'].items()))]
    t.append(table('Exact representation',['Index','State','Exact fraction','Finite decimal','Minimum places','Fits declared'],[(x['index'],x['state'],x['exact'],x['decimal'],x['minimum_places'],x['fits_places']) for x in r['records']]))
    t.append(table('Display and signed error',['Index','Display','Exact error','Tie','Direction'],[(x['index'],x['display'],x['error'],x['tie'],x['error_direction']) for x in r['records']]))
    t.append(table('Literal inputs',['Index','Present','Raw JSON','State'],[(x['index'],x['present'],json.dumps(x['raw'],ensure_ascii=True,sort_keys=True),x['state']) for x in r['records']]))
    t.append('<p>'+escape(r['scope'])+'</p></main></html>')
    return '\n'.join(t)+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
