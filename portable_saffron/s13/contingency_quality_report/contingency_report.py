"""Passive abstract count-table quality report for supplied ordinary values."""
import sys,json
from html import escape
from contingency import load
from sparse_contingency import sparse
def render(d):
    r=sparse(d)
    def cell(v):
        if v is None:return '<span class="unavailable">Unavailable</span>'
        return escape(str(v))
    def table(caption,headers,rows):
        return '<section><h2>'+escape(caption)+'</h2><table><caption>'+escape(caption)+'</caption><thead><tr>'+''.join('<th scope="col">'+escape(x)+'</th>' for x in headers)+'</tr></thead><tbody>\n'+'\n'.join('<tr>'+''.join('<td>'+cell(v)+'</td>' for v in x)+'</tr>' for x in rows)+'\n</tbody></table></section>'
    head='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Abstract count-table reference</title><style>body{font:16px system-ui,sans-serif;background:#f4f7fb;color:#172b4d;margin:0}main{max-width:72rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #c6cfdb;border-radius:.6rem;padding:1rem;margin:1rem 0}h1,h2{line-height:1.25}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{text-align:left;padding:.5rem;overflow-wrap:anywhere;vertical-align:top;border-bottom:1px solid #66758a}th{background:#e9eff8}caption{text-align:left;font-weight:bold;padding:.5rem 0}.unavailable{color:#70411b}.known{color:#0d603e}@media(max-width:600px){main{padding:.5rem}section{padding:.6rem}th,td{padding:.2rem;font-size:.85rem}}</style><main><h1>Abstract count-table reference</h1><p>A descriptive product-of-margins reference requires a complete positive-total table. Missing cells remain unavailable; no statistical inference. Display rounding may change displayed margins.</p>'
    summary=[(k,r[k]) for k in ('rows','columns','declared_cells','observed_cells','coverage','complete','observed_total','full_total','places','mode','zero_expected_cells','descriptive_chi_square','display_total','display_total_error')]
    t=[head,table('Coverage and descriptive reference',['Field','Value'],summary),table('Observation states',['State','Count'],list(r['counts'].items()))]
    t.append(table('Row and column margins',['Axis','Index','Observed cells','Observed total','Full total','Displayed total','Display error'],[(axis,x['index'],x['observed_cells'],x['observed_total'],x['full_total'],x['display_total'],x['display_error']) for axis,key in [('row','row_margins'),('column','column_margins')] for x in r[key]]))
    t.append(table('Exact reference and residuals',['Row','Column','Count','Expected','Residual','Contribution'],[(x['row'],x['column'],x['count'],x['expected'],x['residual'],x['contribution']) for x in r['cells']]))
    t.append(table('Display and raw cells',['Row','Column','Present','Raw JSON','State','Displayed expected','Display error'],[(x['row'],x['column'],x['present'],json.dumps(x['raw'],ensure_ascii=True,sort_keys=True),x['state'],x['display_expected'],x['display_error']) for x in r['cells']]))
    t.append('<p>'+escape(r['scope'])+'</p></main></html>')
    return '\n'.join(t)+'\n'
if __name__=='__main__':
    try:sys.stdout.write(render(load(sys.stdin.read(65537))))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
