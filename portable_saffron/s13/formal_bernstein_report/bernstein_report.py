"""Passive HTML report of formal exact polynomial enclosure evidence."""
import html,json,sys
from bernstein import load
from sparse_bernstein import sparse,BOUND_NAMES

def fmt(v):
    return html.escape('Unavailable' if v is None else json.dumps(v,ensure_ascii=False) if type(v) in (list,dict,bool) else str(v))
def table(title,fields,rows):
    return '<table><caption>'+fmt(title)+'</caption><thead><tr>'+''.join('<th scope="col">'+fmt(k)+'</th>' for k in fields)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+fmt(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table>'
def render(d):
    r=sparse(d)
    summary=[(k,r[k]) for k in ('declared_coefficients','observed_coefficients','coverage','complete','degree','degree_padding','places')]
    states=[(k,v) for k,v in r['counts'].items()]
    coefficients=[(x['index'],x['present'],json.dumps(x['raw'],ensure_ascii=False),x['state'],x['value']) for x in r['records']]
    basis=[(i,*[(r[k][i] if r[k] is not None else None) for k in ('bernstein','left','right')]) for i in range(r['degree']+1)]
    bounds=[]
    for name in BOUND_NAMES:
        b=(r['display_bounds'] or {}).get(name)
        bounds.append((name,*([b['exact'],b['display'],b['overhang'],b['display_width'],b['exact_width']] if b else [None]*5)))
    qs=[tuple(x[k] for k in ('index','t','required_coefficients','required_observed','known_contribution','full_value','half','half_bounds')) for x in r['queries']]
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Formal Bernstein enclosure</title><style>*{box-sizing:border-box}body{margin:0;padding:1rem;background:#F8FAFC;color:#172033;font:1rem/1.5 system-ui,sans-serif}main{max-width:72rem;margin:auto}section{margin:1rem 0}table{border-collapse:collapse;width:100%;table-layout:fixed;margin:1rem 0;background:#FFFFFF;color:#172033}caption{text-align:left;font-weight:bold;color:#115E59}th,td{text-align:left;vertical-align:top;border:1px solid #475569;padding:.4rem;overflow-wrap:anywhere;white-space:pre-wrap}th{background:#115E59;color:#FFFFFF}@media(max-width:40rem){table{font-size:.875rem}th,td{padding:.2rem}h1{font-size:1.4rem}}</style></head><body><main><h1>Formal Bernstein enclosure evidence</h1><p>'+fmt(r['scope'])+'</p>'+table('Summary and coefficient states',['Field','Value'],summary+states)+table('Supplied coefficients',['Index','Present','Raw literal','State','Exact value'],coefficients)+table('Bernstein basis and midpoint halves',['Index','Global','Left','Right'],basis)+table('Exact bounds and outward decimal display',['Scope','Exact','Display','Overhang','Display width','Exact width'],bounds)+table('Query evidence',['Index','t','Required','Observed','Known contribution','Full value','Half','Half bounds'],qs)+'</main></body></html>\n'
if __name__=='__main__':
    try:print(render(load(sys.stdin.read(65537))),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
