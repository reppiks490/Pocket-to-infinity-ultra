"""Passive, scope-labeled exact category pair report."""
import html,json,sys
from category_pairs import load
from sparse_pairs import sparse
from pair_display import METRICS
def fmt(v):
    return html.escape('Unavailable' if v is None else json.dumps(v,ensure_ascii=False) if type(v) in (list,dict,bool) else str(v))
def table(title,fields,rows):
    return '<table><caption>'+fmt(title)+'</caption><thead><tr>'+''.join('<th scope="col">'+fmt(k)+'</th>' for k in fields)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+fmt(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table>'
def render(d):
    r=sparse(d);o=r['observed_subset'];f=r['full_metrics']
    summary=[(k,r[k]) for k in ('declared','observed','coverage','complete','recorded_total','full_total','places','mode')]+list(r['counts'].items())
    def row(k,group=None):
        def value(a):return (a if group is None else a[group])[k] if a else None
        return k,value(o),value(f)
    metrics=[row(k) for k in ('total','declared_categories','nonempty_categories','sum_count_squares','ordered_pairs_without','same_pairs_without','different_pairs_without',*METRICS,'effective_categories')]
    pcts=[row(k,'percentage_display') for k in METRICS]
    rec=[row(k,'reconciliation') for k in ('share_sum_drift','same_with_contribution_drift','same_without_contribution_drift','with_complement_drift','without_complement_drift')]
    byid={x['id']:x for x in o['rows']} if o else {}
    cs=[(x['id'],x['state'],json.dumps(x['raw'],ensure_ascii=False),x['count'],byid.get(x['id'],{}).get('share'),byid.get(x['id'],{}).get('same_with'),byid.get(x['id'],{}).get('same_without')) for x in r['records']]
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Category pair evidence</title><style>*{box-sizing:border-box}body{margin:0;padding:1rem;background:#F8FAFC;color:#172033;font:1rem/1.5 system-ui,sans-serif}main{max-width:72rem;margin:auto}table{border-collapse:collapse;width:100%;table-layout:fixed;margin:1rem 0;background:#FFFFFF;color:#172033}caption{text-align:left;font-weight:bold;color:#115E59}th,td{text-align:left;vertical-align:top;border:1px solid #475569;padding:.4rem;overflow-wrap:anywhere;white-space:pre-wrap}th{background:#115E59;color:#FFFFFF}@media(max-width:40rem){table{font-size:.875rem}th,td{padding:.2rem}h1{font-size:1.4rem}}</style></head><body><main><h1>Exact category pair evidence</h1><p>'+fmt(r['scope'])+'</p>'+table('Coverage and states',['Field','Value'],summary)+table('Exact pair metrics',['Metric','Observed subset','Full population (supplied only)'],metrics)+table('Independent rounded percentages',['Metric','Observed subset','Full supplied counts'],pcts)+table('Rounding drift in percentage points',['Metric','Observed subset','Full supplied counts'],rec)+table('Category evidence — observed subset contributions',['ID','State','Raw literal','Count','Share','Same with replacement','Same without replacement'],cs)+'</main></body></html>\n'
if __name__=='__main__':
    try:print(render(load(sys.stdin.read(65537))),end='')
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
